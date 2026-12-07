// Checkpoint markers: one circle layer; selection through feature state.
import type { ExpressionSpecification, GeoJSONSource, Map } from 'maplibre-gl'

import type { PlanResponse } from '../../../api/types'
import { levelColorMatch } from './expressions'

const SOURCE = 'checkpoints'
export const CHECKPOINT_LAYER = 'checkpoints'
const ID_STRIDE = 100_000

let selectedId: number | null = null

export function featureId(routeIndex: number, checkpointIndex: number): number {
  return routeIndex * ID_STRIDE + checkpointIndex
}

const color = levelColorMatch(['get', 'level'], (level) => level)

export function add(map: Map): void {
  map.addSource(SOURCE, { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
  map.addLayer({
    id: CHECKPOINT_LAYER,
    type: 'circle',
    source: SOURCE,
    paint: {
      'circle-color': color,
      'circle-radius': ['case', ['boolean', ['feature-state', 'selected'], false], 8, 5],
      'circle-stroke-color': [
        'case',
        ['boolean', ['feature-state', 'selected'], false],
        '#1f4e99',
        '#1f262b',
      ],
      'circle-stroke-width': ['case', ['boolean', ['feature-state', 'selected'], false], 3, 2],
    },
  })
}

export function update(map: Map, plan: PlanResponse | null): void {
  selectedId = null
  const features = (plan?.routes ?? []).flatMap((route, routeIndex) =>
    route.checkpoints.map((c) => ({
      type: 'Feature' as const,
      id: featureId(routeIndex, c.index),
      properties: { route: route.id, index: c.index, level: c.level ?? 'UNKNOWN' },
      geometry: { type: 'Point' as const, coordinates: c.position },
    })),
  )
  map.getSource<GeoJSONSource>(SOURCE)?.setData({ type: 'FeatureCollection', features })
}

export function setHighlight(map: Map, routeId: string | null): void {
  const opacity: ExpressionSpecification | number =
    routeId === null ? 1 : ['case', ['==', ['get', 'route'], routeId], 1, 0.35]
  map.setPaintProperty(CHECKPOINT_LAYER, 'circle-opacity', opacity)
  map.setPaintProperty(CHECKPOINT_LAYER, 'circle-stroke-opacity', opacity)
}

export function select(map: Map, id: number | null): void {
  if (selectedId !== null)
    map.setFeatureState({ source: SOURCE, id: selectedId }, { selected: false })
  selectedId = id
  if (id !== null) map.setFeatureState({ source: SOURCE, id }, { selected: true })
}
