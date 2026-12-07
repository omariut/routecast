// Truck markers: one small source of points, updated from truck_positions[hour].
import type { GeoJSONSource, Map } from 'maplibre-gl'

import type { PlanResponse } from '../../../api/types'

const SOURCE = 'trucks'
let tracks: { id: string; positions: [number, number][] }[] = []

export function add(map: Map): void {
  map.addSource(SOURCE, { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
  map.addLayer({
    id: 'trucks',
    type: 'circle',
    source: SOURCE,
    paint: {
      'circle-radius': 10,
      'circle-color': '#1f4e99',
      'circle-stroke-color': '#ffffff',
      'circle-stroke-width': 2,
    },
  })
  map.addLayer({
    id: 'truck-labels',
    type: 'symbol',
    source: SOURCE,
    layout: {
      'text-field': ['get', 'route'],
      'text-font': ['Noto Sans Bold'],
      'text-size': 12,
      'text-allow-overlap': true,
      'icon-allow-overlap': true,
    },
    paint: { 'text-color': '#ffffff' },
  })
}

export function update(map: Map, plan: PlanResponse | null, hour: number): void {
  tracks = (plan?.routes ?? []).map((r) => ({ id: r.id, positions: r.truck_positions }))
  setHour(map, hour)
}

export function setHour(map: Map, hour: number): void {
  const features = tracks.flatMap((t) => {
    const position = t.positions[hour] ?? t.positions[t.positions.length - 1]
    return position
      ? [
          {
            type: 'Feature' as const,
            properties: { route: t.id },
            geometry: { type: 'Point' as const, coordinates: position },
          },
        ]
      : []
  })
  map.getSource<GeoJSONSource>(SOURCE)?.setData({ type: 'FeatureCollection', features })
}
