import type { ExpressionSpecification } from 'maplibre-gl'

import { LEVELS, LEVEL_COLOR, UNKNOWN_COLOR } from '../../../lib/levels'

/** A match expression from a level property to its colour. */
export function levelColorMatch(
  input: ExpressionSpecification,
  keyOf: (level: (typeof LEVELS)[number], value: number) => string | number,
  fallback: string = UNKNOWN_COLOR,
): ExpressionSpecification {
  const pairs = LEVELS.flatMap((level, value) => [keyOf(level, value), LEVEL_COLOR[level]])
  return ['match', input, ...pairs, fallback] as unknown as ExpressionSpecification
}
