import { memo } from 'react'

import type { Level, RoutePlan } from '../../api/types'
import { levelColor, levelLabel } from '../../lib/levels'
import { useHour } from '../../lib/hourStore'
import styles from './Results.module.css'

const WIDTH = 1000
const HEIGHT = 22
const ROAD_Y = 4
const ROAD_H = 14
const LANE_H = 6
const GAP = 3 // gap between stretches of different level, in viewBox units
const MAX_TICKS = 60

interface Stretch {
  from: number
  to: number
  level: Level
  checkpointIndex: number
  reason: string
}

/** Merge consecutive segments of the same level into one painted stretch. */
function stretches(route: RoutePlan): Stretch[] {
  const out: Stretch[] = []
  for (const seg of route.segments) {
    const last = out[out.length - 1]
    if (last && last.level === seg.level) {
      last.to = seg.to_mile
    } else {
      const reason = route.checkpoints[seg.checkpoint_index]?.reason ?? ''
      out.push({
        from: seg.from_mile,
        to: seg.to_mile,
        level: seg.level,
        checkpointIndex: seg.checkpoint_index,
        reason,
      })
    }
  }
  return out
}

interface Props {
  route: RoutePlan
  scaleMiles: number
  onSelectCheckpoint: (index: number) => void
}

function Truck({ route, scale }: { route: RoutePlan; scale: number }) {
  const hour = useHour()
  const mile = route.truck_miles[hour] ?? 0
  const x = mile * scale
  return (
    <g transform={`translate(${x} 0)`} className={styles.stripTruck}>
      <path d={`M -7 0 L 7 0 L 0 ${ROAD_Y + 2} Z`} />
    </g>
  )
}

export const RoadStrip = memo(function RoadStrip({ route, scaleMiles, onSelectCheckpoint }: Props) {
  const scale = WIDTH / scaleMiles
  const end = route.summary.distance_miles * scale
  const parts = stretches(route)
  const ticks = route.checkpoints.length <= MAX_TICKS ? route.checkpoints : []
  const summary = parts.map((p) => `${levelLabel(p.level)} ${Math.round(p.to - p.from)} mi`)

  return (
    <svg
      className={styles.strip}
      viewBox={`-8 0 ${WIDTH + 16} ${HEIGHT}`}
      preserveAspectRatio="none"
      role="img"
      aria-label={`Route ${route.id} by mile: ${summary.join(', ')}`}
    >
      <rect x={0} y={ROAD_Y} width={end} height={ROAD_H} rx={3} className={styles.stripRoad} />
      {parts.map((p, i) => {
        const x = p.from * scale + (i === 0 ? 2 : GAP / 2)
        const w = Math.max(1, (p.to - p.from) * scale - (i === 0 ? 2 : GAP / 2) - GAP / 2)
        return (
          <rect
            key={`${p.from}-${p.checkpointIndex}`}
            x={x}
            y={ROAD_Y + (ROAD_H - LANE_H) / 2}
            width={w}
            height={LANE_H}
            fill={levelColor(p.level)}
            className={styles.stripLane}
            data-unknown={p.level === null}
            onClick={() => onSelectCheckpoint(p.checkpointIndex)}
          >
            <title>{`${levelLabel(p.level)}, mile ${Math.round(p.from)} to ${Math.round(p.to)}. ${p.reason}`}</title>
          </rect>
        )
      })}
      {ticks.map((c) => (
        <line
          key={c.index}
          x1={c.mile * scale}
          x2={c.mile * scale}
          y1={ROAD_Y + 1}
          y2={ROAD_Y + 3}
          className={styles.stripTick}
        />
      ))}
      <Truck route={route} scale={scale} />
    </svg>
  )
})
