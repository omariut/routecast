import type { ReactNode } from 'react'

import type { Notice, PlanResponse, TripInput } from '../../api/types'
import { formatDateTime, formatLoad } from '../../lib/format'
import { CheckpointList } from './CheckpointList'
import styles from './Results.module.css'
import { RouteCard } from './RouteCard'

interface Props {
  trip: TripInput
  plan: PlanResponse
  intervalControl: ReactNode
  refreshing: boolean
  selectedRoute: string | null
  selectedCheckpoint: number | null
  onEdit: () => void
  onSelectRoute: (id: string) => void
  onSelectCheckpoint: (route: string, index: number) => void
}

function NoticeLine({ notice }: { notice: Notice }) {
  return (
    <li className={styles.notice} data-severity={notice.severity} data-code={notice.code}>
      <span className={styles.noticeGlyph} aria-hidden>
        {notice.severity === 'warning' ? '!' : 'i'}
      </span>
      <span>
        {notice.route_id && <strong>Route {notice.route_id}: </strong>}
        {notice.message}
      </span>
    </li>
  )
}

export function Results({
  trip,
  plan,
  intervalControl,
  refreshing,
  selectedRoute,
  selectedCheckpoint,
  onEdit,
  onSelectRoute,
  onSelectCheckpoint,
}: Props) {
  const ok = plan.status === 'ok'
  const leadId = ok ? plan.recommended_route_id : plan.least_bad_route_id
  const ranked = [...plan.routes].sort((a, b) => a.rank - b.rank)
  const scaleMiles = Math.max(...plan.routes.map((r) => r.summary.distance_miles))
  const selected = plan.routes.find((r) => r.id === selectedRoute) ?? null
  // Route-specific notices are shown on their route card only.
  const ordered = plan.notices
    .filter((n) => n.route_id === null)
    .sort((a, b) => (a.severity === b.severity ? 0 : a.severity === 'warning' ? -1 : 1))

  return (
    <div className={styles.results} aria-busy={refreshing}>
      <section className={styles.tripSummary} aria-label="Trip">
        <div>
          <p className={styles.tripRoute}>
            {trip.origin.label} to {trip.destination.label}
          </p>
          <p className={styles.meta}>
            {formatDateTime(trip.departure_at)}, {formatLoad(trip.load_lb)}
          </p>
        </div>
        <button type="button" className={styles.link} onClick={onEdit}>
          Edit trip
        </button>
      </section>

      {intervalControl}

      <section
        className={styles.recommendation}
        data-status={plan.status}
        aria-live="polite"
        aria-label="Recommendation"
      >
        <h2 className={styles.recTitle}>
          {ok ? `Take Route ${leadId}` : 'Don’t depart at this time'}
        </h2>
        {!ok && <p className={styles.recSub}>Least bad option: Route {leadId}</p>}
        <p className={styles.recReason}>{plan.reason}</p>
      </section>

      {ordered.length > 0 && (
        <ul className={styles.notices} aria-label="Notices">
          {ordered.map((n) => (
            <NoticeLine key={`${n.code}-${n.route_id ?? ''}`} notice={n} />
          ))}
        </ul>
      )}

      <section aria-label="Routes" className={styles.cards}>
        {ranked.map((route) => (
          <RouteCard
            key={route.id}
            route={route}
            scaleMiles={scaleMiles}
            role={route.id === leadId ? (ok ? 'recommended' : 'least-bad') : 'other'}
            selected={route.id === selectedRoute}
            notices={plan.notices.filter((n) => n.route_id === route.id)}
            onSelect={() => onSelectRoute(route.id)}
            onSelectCheckpoint={(index) => onSelectCheckpoint(route.id, index)}
          />
        ))}
      </section>

      {selected && (
        <CheckpointList
          route={selected}
          selectedIndex={selectedCheckpoint}
          onSelect={(index) => onSelectCheckpoint(selected.id, index)}
        />
      )}
    </div>
  )
}
