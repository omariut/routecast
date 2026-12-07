// Level display: label and colour, defined once. Colours were validated with the
// dataviz palette script: adjacent pairs separate for colour-blind and normal vision.
import type { Level, LevelName } from '../api/types'

export const LEVELS: LevelName[] = ['LOW', 'MODERATE', 'HIGH', 'SEVERE', 'NO_TRAVEL']

export const LEVEL_LABEL: Record<LevelName, string> = {
  LOW: 'Low',
  MODERATE: 'Moderate',
  HIGH: 'High',
  SEVERE: 'Severe',
  NO_TRAVEL: 'No travel',
}

export const LEVEL_COLOR: Record<LevelName, string> = {
  LOW: '#80ddbd',
  MODERATE: '#cfa508',
  HIGH: '#dc6100',
  SEVERE: '#b71532',
  NO_TRAVEL: '#52134f',
}

export const UNKNOWN_COLOR = '#8a9099'
export const UNKNOWN_LABEL = 'Unknown'

/** Text colour that reads on each fill. */
export const LEVEL_INK: Record<LevelName | 'UNKNOWN', string> = {
  LOW: '#1f262b',
  MODERATE: '#1f262b',
  HIGH: '#1f262b',
  SEVERE: '#ffffff',
  NO_TRAVEL: '#ffffff',
  UNKNOWN: '#1f262b',
}

export function levelKey(level: Level): LevelName | 'UNKNOWN' {
  return level ?? 'UNKNOWN'
}

export function levelLabel(level: Level): string {
  return level === null ? UNKNOWN_LABEL : LEVEL_LABEL[level]
}

export function levelColor(level: Level): string {
  return level === null ? UNKNOWN_COLOR : LEVEL_COLOR[level]
}

/** Heatmap characters: '0'..'4' are level values, 'x' is unknown. */
export function levelFromChar(char: string | undefined): Level {
  const index = char === undefined ? NaN : Number(char)
  return Number.isInteger(index) ? (LEVELS[index] ?? null) : null
}

/** Publishes the colours as CSS variables so styles and the map share one source. */
export function installLevelColors(root: HTMLElement = document.documentElement): void {
  for (const level of LEVELS) {
    root.style.setProperty(`--level-${level.toLowerCase()}`, LEVEL_COLOR[level])
    root.style.setProperty(`--level-${level.toLowerCase()}-ink`, LEVEL_INK[level])
  }
  root.style.setProperty('--level-unknown', UNKNOWN_COLOR)
  root.style.setProperty('--level-unknown-ink', LEVEL_INK.UNKNOWN)
}
