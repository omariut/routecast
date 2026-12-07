// The API contract (docs/ARCHITECTURE.md). Coordinates are [longitude, latitude].

export type Position = [number, number]
export type LevelName = 'LOW' | 'MODERATE' | 'HIGH' | 'SEVERE' | 'NO_TRAVEL'
export type Level = LevelName | null // null = unknown
export type Interval = 10 | 25 | 50

export interface Place {
  label: string
  position: Position
}

export interface PlacesResponse {
  places: Place[]
}

export interface TripInput {
  origin: Place
  destination: Place
  departure_at: string
  load_lb: number
}

export interface PlanRequest extends TripInput {
  interval_miles: Interval
}

export interface Notice {
  code: 'fewer_routes' | 'continuous_driving' | 'weather_unavailable' | 'demo_weather'
  severity: 'info' | 'warning'
  route_id: string | null
  message: string
}

export interface RouteSummary {
  distance_miles: number
  duration_seconds: number
  arrival_at: string
  miles_by_level: Record<LevelName, number>
  unknown_miles: number
  average_risk: number | null
  worst_checkpoint_index: number | null
  worst_reason: string | null
}

export interface Checkpoint {
  index: number
  position: Position
  mile: number
  eta: string
  wind_sustained_mph: number | null
  wind_gust_mph: number | null
  wind_mph: number | null
  rain_in_per_hr: number | null
  snow_in_per_hr: number | null
  level: Level
  driver: 'wind' | 'rain' | 'snow' | null
  reason: string
}

export interface Segment {
  checkpoint_index: number
  from_mile: number
  to_mile: number
  miles: number
  level: Level
  geometry: Position[]
}

export interface RoutePlan {
  id: string
  rank: number
  summary: RouteSummary
  checkpoints: Checkpoint[]
  segments: Segment[]
  truck_positions: Position[]
  truck_miles: number[]
}

export interface PlanResponse {
  status: 'ok' | 'do_not_depart'
  recommended_route_id: string | null
  least_bad_route_id: string | null
  reason: string
  bounds: [Position, Position]
  notices: Notice[]
  routes: RoutePlan[]
}

export interface HeatmapReady {
  status: 'ok'
  cell_size_degrees: number
  points: Position[]
  levels_by_hour: string[] // char i of string h: level value of points[i] at hour h, 'x' = unknown
  notice?: string
}

export interface HeatmapUnavailable {
  status: 'unavailable'
  message: string
}

export type HeatmapResponse = HeatmapReady | HeatmapUnavailable

export interface ApiErrorBody {
  error: { code: string; message: string; fields?: Record<string, string> }
}
