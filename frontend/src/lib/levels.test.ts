import { describe, expect, it } from 'vitest'

import { LEVELS, levelColor, levelFromChar, levelLabel, UNKNOWN_COLOR } from './levels'

describe('levels', () => {
  it('maps heatmap characters to levels and x to unknown', () => {
    expect(LEVELS.map((_, i) => levelFromChar(String(i)))).toEqual(LEVELS)
    expect(levelFromChar('x')).toBeNull()
    expect(levelFromChar(undefined)).toBeNull()
  })

  it('never gives unknown a level colour or label', () => {
    expect(levelColor(null)).toBe(UNKNOWN_COLOR)
    expect(levelLabel(null)).toBe('Unknown')
    expect(LEVELS.map(levelColor)).not.toContain(UNKNOWN_COLOR)
  })
})
