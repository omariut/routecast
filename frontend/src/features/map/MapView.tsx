import { LngLatBounds, type MapLayerMouseEvent, Popup } from 'maplibre-gl'
import { memo, type ReactNode, useEffect, useLayoutEffect, useMemo, useRef } from 'react'
import { createPortal } from 'react-dom'

import type { HeatmapResponse, PlanResponse, Position } from '../../api/types'
import { hourStore } from '../../lib/hourStore'
import * as checkpoints from './layers/checkpoints'
import * as heatmapLayer from './layers/heatmap'
import * as routes from './layers/routes'
import * as trucks from './layers/trucks'
import styles from './Map.module.css'
import { useMapInstance } from './useMapInstance'

interface Props {
  plan: PlanResponse | null
  heatmap: HeatmapResponse | null
  selectedRoute: string | null
  selectedCheckpoint: { route: string; index: number } | null
  onSelectCheckpoint: (route: string, index: number) => void
  onClosePopup: () => void
  popup: ReactNode
}

const PADDING = { top: 60, bottom: 130, left: 60, right: 60 }
const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

function boundsOf(points: Position[]): LngLatBounds | null {
  if (points.length === 0) return null
  const bounds = new LngLatBounds(points[0], points[0])
  points.forEach((p) => bounds.extend(p))
  return bounds
}

export const MapView = memo(function MapView({
  plan,
  heatmap,
  selectedRoute,
  selectedCheckpoint,
  onSelectCheckpoint,
  onClosePopup,
  popup,
}: Props) {
  const { container, map } = useMapInstance()
  const popupNode = useMemo(() => document.createElement('div'), [])
  const popupRef = useRef<Popup | null>(null)
  const handlers = useRef({ onSelectCheckpoint, onClosePopup })
  useLayoutEffect(() => {
    handlers.current = { onSelectCheckpoint, onClosePopup }
  })

  // Trip data: replace source data, never recreate layers.
  useEffect(() => {
    if (!map) return
    routes.update(map, plan)
    checkpoints.update(map, plan)
    trucks.update(map, plan, hourStore.get())
    if (plan) {
      const [sw, ne] = plan.bounds
      map.fitBounds([sw, ne], { padding: PADDING, duration: reducedMotion() ? 0 : 600 })
    }
  }, [map, plan])

  useEffect(() => {
    if (!map) return
    heatmapLayer.update(map, heatmap?.status === 'ok' ? heatmap : null, hourStore.get())
  }, [map, heatmap])

  // Slider: follow the hour outside React, at most once per frame.
  useEffect(() => {
    if (!map) return
    let frame = 0
    const unsubscribe = hourStore.subscribe((hour) => {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(() => {
        heatmapLayer.setHour(map, hour)
        trucks.setHour(map, hour)
      })
    })
    return () => {
      cancelAnimationFrame(frame)
      unsubscribe()
    }
  }, [map])

  // Highlight and focus the selected route.
  const highlight = selectedRoute ?? plan?.recommended_route_id ?? plan?.least_bad_route_id ?? null
  useEffect(() => {
    if (!map) return
    routes.setHighlight(map, plan ? highlight : null)
    checkpoints.setHighlight(map, plan ? highlight : null)
  }, [map, plan, highlight])

  const lastFocused = useRef<string | null>(null)
  useEffect(() => {
    if (!map || !plan || !selectedRoute) return
    if (lastFocused.current === null) {
      lastFocused.current = selectedRoute // first selection comes with the trip fit
      return
    }
    if (lastFocused.current === selectedRoute) return
    lastFocused.current = selectedRoute
    const route = plan.routes.find((r) => r.id === selectedRoute)
    const bounds = route && boundsOf(route.segments.flatMap((s) => s.geometry))
    if (bounds) map.fitBounds(bounds, { padding: PADDING, duration: reducedMotion() ? 0 : 250 })
  }, [map, plan, selectedRoute])

  useEffect(() => {
    lastFocused.current = null
  }, [plan?.routes])

  // Checkpoint clicks.
  useEffect(() => {
    if (!map) return
    const layer = checkpoints.CHECKPOINT_LAYER
    const click = (event: MapLayerMouseEvent) => {
      const props = event.features?.[0]?.properties
      if (props) handlers.current.onSelectCheckpoint(String(props.route), Number(props.index))
    }
    const enter = () => (map.getCanvas().style.cursor = 'pointer')
    const leave = () => (map.getCanvas().style.cursor = '')
    map.on('click', layer, click)
    map.on('mouseenter', layer, enter)
    map.on('mouseleave', layer, leave)
    return () => {
      map.off('click', layer, click)
      map.off('mouseenter', layer, enter)
      map.off('mouseleave', layer, leave)
    }
  }, [map])

  // Selected checkpoint: feature state plus a popover rendered by React.
  useEffect(() => {
    if (!map || !plan) return
    const routeIndex = plan.routes.findIndex((r) => r.id === selectedCheckpoint?.route)
    const checkpoint =
      routeIndex >= 0 ? plan.routes[routeIndex]?.checkpoints[selectedCheckpoint!.index] : undefined
    checkpoints.select(map, checkpoint ? checkpoints.featureId(routeIndex, checkpoint.index) : null)
    popupRef.current?.remove()
    popupRef.current = null
    if (!checkpoint) return
    const instance = new Popup({ closeButton: false, maxWidth: '300px', offset: 14 })
      .setLngLat(checkpoint.position)
      .setDOMContent(popupNode)
      .addTo(map)
    instance.on('close', () => {
      if (popupRef.current === instance) handlers.current.onClosePopup()
    })
    popupRef.current = instance
    if (!map.getBounds().contains(checkpoint.position)) map.easeTo({ center: checkpoint.position })
  }, [map, plan, selectedCheckpoint, popupNode])

  return (
    <div className={styles.mapWrap}>
      <div
        ref={container}
        className={styles.map}
        aria-label="Map of routes and weather"
        role="region"
      />
      {selectedCheckpoint && createPortal(popup, popupNode)}
    </div>
  )
})
