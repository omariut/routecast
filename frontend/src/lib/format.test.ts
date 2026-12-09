import { describe, expect, it } from 'vitest'

import {
  formatDateTime,
  formatDuration,
  formatMiles,
  formatNumber,
  formatRate,
  hourLabel,
  timeZoneLabel,
} from './format'

describe('format', () => {
  it('formats durations as hours and minutes', () => {
    expect(formatDuration(8 * 3600 + 40 * 60)).toBe('8 h 40 min')
    expect(formatDuration(3600)).toBe('1 h')
    expect(formatDuration(25 * 60)).toBe('25 min')
  })

  it('rounds miles to whole numbers with a unit', () => {
    expect(formatMiles(603.4)).toBe('603 mi')
    expect(formatMiles(1234.6)).toBe('1,235 mi')
    expect(formatMiles(0.15)).toBe('<1 mi')
    expect(formatMiles(0)).toBe('0 mi')
  })

  it('never shows a missing value as zero', () => {
    expect(formatNumber(null, 'mph')).toBe('Unknown')
    expect(formatRate(null)).toBe('Unknown')
    expect(formatRate(0)).toBe('0.00 in/h')
  })

  it('labels times with their zone', () => {
    expect(formatDateTime('2026-12-08T14:00:00Z', 'UTC')).toBe('Tue 8 Dec, 14:00 UTC')
    expect(timeZoneLabel(new Date('2026-12-08T14:00:00Z'), 'UTC')).toBe('UTC')
  })

  it('labels slider hours', () => {
    expect(hourLabel(0)).toBe('Departure')
    expect(hourLabel(9)).toBe('+9 h')
  })
})

describe('formatTimeShort', () => {
  it('gives weekday and time', async () => {
    const { formatTimeShort } = await import('./format')
    expect(formatTimeShort('2026-12-08T14:05:00Z', 'UTC')).toBe('Tue 14:05')
  })
})
