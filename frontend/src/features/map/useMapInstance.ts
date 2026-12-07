import { AttributionControl, Map, NavigationControl, setWorkerUrl } from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
import { useEffect, useRef, useState } from 'react'

import * as checkpoints from './layers/checkpoints'
import * as heatmap from './layers/heatmap'
import * as routes from './layers/routes'
import * as trucks from './layers/trucks'

// The bundler moves MapLibre away from its worker file; point it at the bundled worker.
setWorkerUrl(workerUrl)

const STYLE_URL = 'https://tiles.openfreemap.org/styles/positron'
const US_CENTER: [number, number] = [-98.5, 39.5]

/** Creates the single map instance once, adds every layer once, disposes on unmount. */
export function useMapInstance() {
  const container = useRef<HTMLDivElement>(null)
  const [map, setMap] = useState<Map | null>(null)

  useEffect(() => {
    if (!container.current) return
    const instance = new Map({
      container: container.current,
      style: STYLE_URL,
      center: US_CENTER,
      zoom: 3.4,
      attributionControl: false,
      dragRotate: false,
      pitchWithRotate: false,
    })
    instance.touchZoomRotate.disableRotation()
    instance.addControl(new NavigationControl({ showCompass: false }), 'top-right')
    instance.addControl(
      new AttributionControl({
        compact: true,
        customAttribution: [
          'Routes © TomTom',
          '<a href="https://open-meteo.com/" target="_blank" rel="noopener">Weather data by Open-Meteo.com</a>',
        ],
      }),
      'bottom-right',
    )
    instance.on('load', () => {
      const firstSymbol = instance.getStyle().layers.find((layer) => layer.type === 'symbol')?.id
      heatmap.add(instance, firstSymbol)
      routes.add(instance)
      checkpoints.add(instance)
      trucks.add(instance)
      setMap(instance)
    })
    return () => {
      setMap(null)
      instance.remove()
    }
  }, [])

  return { container, map }
}
