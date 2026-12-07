import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { fetchHeatmap, planTrip, searchPlaces } from './client'
import type { Interval, TripInput } from './types'

export function usePlaceSearch(query: string) {
  const q = query.trim()
  return useQuery({
    queryKey: ['places', q.toLowerCase()],
    queryFn: ({ signal }) => searchPlaces(q, signal),
    enabled: q.length >= 2,
    staleTime: 60 * 60 * 1000,
  })
}

export function usePlanTrip(trip: TripInput | null, interval: Interval) {
  return useQuery({
    queryKey: ['plan', trip, interval],
    queryFn: ({ signal }) => planTrip({ ...trip!, interval_miles: interval }, signal),
    enabled: trip !== null,
    staleTime: 10 * 60 * 1000,
    placeholderData: keepPreviousData,
    retry: false,
  })
}

export function useHeatmap(trip: TripInput | null, enabled: boolean) {
  return useQuery({
    queryKey: ['heatmap', trip],
    queryFn: ({ signal }) => fetchHeatmap(trip!, signal),
    enabled: trip !== null && enabled,
    staleTime: 10 * 60 * 1000,
    retry: false,
  })
}
