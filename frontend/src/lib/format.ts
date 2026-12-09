// Display formatting only. All values arrive computed from the backend.

export function formatMiles(miles: number): string {
  if (miles > 0 && miles < 0.5) return '<1 mi'
  return `${Math.round(miles).toLocaleString('en-US')} mi`
}

export function formatDuration(seconds: number): string {
  const minutes = Math.round(seconds / 60)
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  if (h === 0) return `${m} min`
  return m === 0 ? `${h} h` : `${h} h ${m} min`
}

export function formatNumber(value: number | null, unit: string, decimals = 0): string {
  if (value === null) return 'Unknown'
  return `${value.toLocaleString('en-US', { maximumFractionDigits: decimals })} ${unit}`
}

export function formatRate(value: number | null): string {
  if (value === null) return 'Unknown'
  return `${value.toFixed(2)} in/h`
}

export function formatLoad(pounds: number): string {
  return `${pounds.toLocaleString('en-US')} lb`
}

const dateTime = (timeZone?: string) =>
  new Intl.DateTimeFormat('en-GB', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
    timeZoneName: 'short',
    timeZone,
  })

/** "Tue 8 Dec, 14:00 CET" in the browser's time zone (or the one given, for tests). */
export function formatDateTime(iso: string, timeZone?: string): string {
  const parts = dateTime(timeZone).formatToParts(new Date(iso))
  const get = (type: Intl.DateTimeFormatPartTypes) => parts.find((p) => p.type === type)?.value
  return `${get('weekday')} ${get('day')} ${get('month')}, ${get('hour')}:${get('minute')} ${get('timeZoneName')}`
}

/** Short label for the browser's time zone, e.g. "CET" or "GMT+5:30". */
export function timeZoneLabel(at: Date = new Date(), timeZone?: string): string {
  const parts = new Intl.DateTimeFormat('en-GB', { timeZoneName: 'short', timeZone }).formatToParts(
    at,
  )
  return parts.find((p) => p.type === 'timeZoneName')?.value ?? 'local time'
}

/** Value for <input type="datetime-local"> from a Date, in local time. */
export function toLocalInputValue(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

/** Local datetime-local value to an ISO UTC string. */
export function localInputToUtc(value: string): string {
  return new Date(value).toISOString().replace(/\.\d{3}Z$/, 'Z')
}

export function hourLabel(hour: number): string {
  return hour === 0 ? 'Departure' : `+${hour} h`
}

/** Compact "Mon 22:01" for tables, whose header carries the zone label. */
export function formatTimeShort(iso: string, timeZone?: string): string {
  const parts = new Intl.DateTimeFormat('en-GB', {
    weekday: 'short',
    hour: '2-digit',
    minute: '2-digit',
    timeZone,
  }).formatToParts(new Date(iso))
  const get = (type: Intl.DateTimeFormatPartTypes) => parts.find((p) => p.type === type)?.value
  return `${get('weekday')} ${get('hour')}:${get('minute')}`
}
