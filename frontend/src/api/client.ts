import type {
  ApiErrorBody,
  HeatmapResponse,
  PlacesResponse,
  PlanRequest,
  PlanResponse,
  TripInput,
} from './types'

export class ApiError extends Error {
  readonly code: string
  readonly fields: Record<string, string>

  constructor(code: string, message: string, fields: Record<string, string> = {}) {
    super(message)
    this.code = code
    this.fields = fields
  }
}

async function request<T>(url: string, init: RequestInit = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(url, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...init.headers },
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new ApiError(
      'network',
      'RouteCast is not reachable. Check your connection and try again.',
    )
  }
  const body: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    const err = (body as ApiErrorBody | null)?.error
    throw new ApiError(
      err?.code ?? 'unexpected',
      err?.message ?? `Something went wrong (HTTP ${response.status}). Try again.`,
      err?.fields,
    )
  }
  return body as T
}

export function searchPlaces(query: string, signal?: AbortSignal): Promise<PlacesResponse> {
  return request(`/api/places?q=${encodeURIComponent(query)}`, { signal })
}

export function planTrip(input: PlanRequest, signal?: AbortSignal): Promise<PlanResponse> {
  return request('/api/trips/plan', { method: 'POST', body: JSON.stringify(input), signal })
}

export function fetchHeatmap(input: TripInput, signal?: AbortSignal): Promise<HeatmapResponse> {
  return request('/api/heatmap', { method: 'POST', body: JSON.stringify(input), signal })
}
