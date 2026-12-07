import type { Notice, RoutePlan } from '../../api/types'
import { formatDateTime, formatDuration, formatMiles } from '../../lib/format'
import { LEVELS, LEVEL_LABEL, levelColor } from '../../lib/levels'
import styles from './Results.module.css'
import { RoadStrip } from './RoadStrip'

interface Props {
  route: RoutePlan
  scaleMiles: number
  role: 'recommended' | 'least-bad' | 'other'
  selected: boolean
  notices: Notice[]
  onSelect: () => void
  onSelectCheckpoint: (index: number) => void
}

const ROLE_TEXT = { recommended: 'Recommended', 'least-bad': 'Least bad', other: null }

export function RouteCard({
  route,
  scaleMiles,
  role,
  selected,
  notices,
  onSelect,
  onSelectCheckpoint,
}: Props) {
  const s = route.summary
  const levels = LEVELS.filter((level) => s.miles_by_level[level] >= 0.5)
  return (
    <article className={styles.card} data-selected={selected} aria-label={`Route ${route.id}`}>
      <button
        type="button"
        className={styles.cardButton}
        onClick={onSelect}
        aria-pressed={selected}
      >
        <span className={styles.badge} aria-hidden>
          {route.id}
        </span>
        <span className={styles.cardTitle}>
          <span className={styles.cardName}>Route {route.id}</span>
          {ROLE_TEXT[role] && <span className={styles.role}>{ROLE_TEXT[role]}</span>}
        </span>
        <span className={styles.rank}>Rank {route.rank}</span>
      </button>

      <dl className={styles.facts}>
        <div>
          <dt>Driving</dt>
          <dd>{formatDuration(s.duration_seconds)}</dd>
        </div>
        <div>
          <dt>Distance</dt>
          <dd>{formatMiles(s.distance_miles)}</dd>
        </div>
        <div>
          <dt>Arrives</dt>
          <dd>{formatDateTime(s.arrival_at)}</dd>
        </div>
      </dl>

      <RoadStrip route={route} scaleMiles={scaleMiles} onSelectCheckpoint={onSelectCheckpoint} />

      <ul className={styles.levelMiles}>
        {levels.map((level) => (
          <li key={level}>
            <span className={styles.swatch} style={{ background: levelColor(level) }} />
            {LEVEL_LABEL[level]} {formatMiles(s.miles_by_level[level])}
          </li>
        ))}
        {s.unknown_miles >= 0.5 && (
          <li>
            <span className={styles.swatch} data-unknown style={{ background: levelColor(null) }} />
            Unknown {formatMiles(s.unknown_miles)}
          </li>
        )}
      </ul>

      {s.average_risk !== null && (
        <p className={styles.meta}>Average risk {s.average_risk.toFixed(1)} of 4</p>
      )}
      {s.unknown_miles >= 0.5 && (
        <p className={styles.cardWarning}>
          Weather is unknown for {formatMiles(s.unknown_miles)} of this route.
        </p>
      )}
      {notices.map((n) => (
        <p key={n.code} className={styles.cardNote}>
          {n.message}
        </p>
      ))}
    </article>
  )
}
