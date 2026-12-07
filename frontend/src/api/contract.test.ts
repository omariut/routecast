// The TypeScript contract must name exactly the fields of the shared samples in
// contracts/. The key lists below are checked against the types by the compiler
// (satisfies Record<keyof T, true>), and against the samples by this test.
import { describe, expect, it } from 'vitest'

import errorSample from '../../../contracts/error.json'
import heatmapSample from '../../../contracts/heatmap.json'
import unavailableSample from '../../../contracts/heatmap_unavailable.json'
import placesSample from '../../../contracts/places.json'
import planSample from '../../../contracts/plan.json'
import type {
  Checkpoint,
  HeatmapReady,
  HeatmapUnavailable,
  Notice,
  Place,
  PlanResponse,
  RoutePlan,
  RouteSummary,
  Segment,
} from './types'

const keys = <T>(spec: Record<keyof T, true>) => Object.keys(spec).sort()
const sorted = (value: object) => Object.keys(value).sort()

const PLAN = keys<PlanResponse>({
  status: true,
  recommended_route_id: true,
  least_bad_route_id: true,
  reason: true,
  bounds: true,
  notices: true,
  routes: true,
})
const NOTICE = keys<Notice>({ code: true, severity: true, route_id: true, message: true })
const ROUTE = keys<RoutePlan>({
  id: true,
  rank: true,
  summary: true,
  checkpoints: true,
  segments: true,
  truck_positions: true,
  truck_miles: true,
})
const SUMMARY = keys<RouteSummary>({
  distance_miles: true,
  duration_seconds: true,
  arrival_at: true,
  miles_by_level: true,
  unknown_miles: true,
  average_risk: true,
  worst_checkpoint_index: true,
  worst_reason: true,
})
const CHECKPOINT = keys<Checkpoint>({
  index: true,
  position: true,
  mile: true,
  eta: true,
  wind_sustained_mph: true,
  wind_gust_mph: true,
  wind_mph: true,
  rain_in_per_hr: true,
  snow_in_per_hr: true,
  level: true,
  driver: true,
  reason: true,
})
const SEGMENT = keys<Segment>({
  checkpoint_index: true,
  from_mile: true,
  to_mile: true,
  miles: true,
  level: true,
  geometry: true,
})
const HEATMAP = keys<HeatmapReady>({
  status: true,
  cell_size_degrees: true,
  points: true,
  levels_by_hour: true,
  notice: true,
})
const UNAVAILABLE = keys<HeatmapUnavailable>({ status: true, message: true })
const PLACE = keys<Place>({ label: true, position: true })

describe('API contract', () => {
  it('plan response matches the shared sample', () => {
    expect(sorted(planSample)).toEqual(PLAN)
    expect(sorted(planSample.notices[0]!)).toEqual(NOTICE)
    const route = planSample.routes[0]!
    expect(sorted(route)).toEqual(ROUTE)
    expect(sorted(route.summary)).toEqual(SUMMARY)
    expect(sorted(route.checkpoints[0]!)).toEqual(CHECKPOINT)
    expect(sorted(route.segments[0]!)).toEqual(SEGMENT)
    expect(sorted(route.summary.miles_by_level)).toEqual([
      'HIGH',
      'LOW',
      'MODERATE',
      'NO_TRAVEL',
      'SEVERE',
    ])
  })

  it('heatmap responses match the shared samples', () => {
    expect(sorted(heatmapSample)).toEqual(HEATMAP) // demo sample carries the optional notice
    expect(sorted(unavailableSample)).toEqual(UNAVAILABLE)
    expect(heatmapSample.levels_by_hour[0]!.length).toBe(heatmapSample.points.length)
  })

  it('places and errors match the shared samples', () => {
    expect(sorted(placesSample.places[0]!)).toEqual(PLACE)
    expect(sorted(errorSample.error)).toEqual(['code', 'fields', 'message'])
  })
})
