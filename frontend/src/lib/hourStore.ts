// The slider hour lives outside React state so the map can follow it
// imperatively without re-rendering. Components read it with useHour().
import { useSyncExternalStore } from 'react'

type Listener = (hour: number) => void

let current = 0
const listeners = new Set<Listener>()

export const hourStore = {
  get: () => current,
  set(hour: number) {
    if (hour === current) return
    current = hour
    listeners.forEach((listener) => listener(hour))
  },
  subscribe(listener: Listener): () => void {
    listeners.add(listener)
    return () => listeners.delete(listener)
  },
}

export function useHour(): number {
  return useSyncExternalStore(hourStore.subscribe, hourStore.get)
}
