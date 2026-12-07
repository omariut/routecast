import type { Checkpoint } from '../../api/types'
import { formatDateTime, formatNumber, formatRate } from '../../lib/format'
import { LevelTag } from './LevelTag'
import styles from './Results.module.css'

interface Props {
  routeId: string
  checkpoint: Checkpoint
  onClose: () => void
}

export function CheckpointDetails({ routeId, checkpoint: c, onClose }: Props) {
  const ratedGust = c.wind_mph !== null && c.wind_mph === c.wind_gust_mph
  return (
    <div
      className={styles.details}
      role="dialog"
      aria-label={`Checkpoint at mile ${Math.round(c.mile)}`}
    >
      <div className={styles.detailsHead}>
        <p className={styles.detailsTitle}>
          Route {routeId}, mile {Math.round(c.mile)}
        </p>
        <button type="button" className={styles.close} onClick={onClose} aria-label="Close">
          ×
        </button>
      </div>
      <p className={styles.detailsEta}>Arrives {formatDateTime(c.eta)}</p>
      <dl className={styles.detailsGrid}>
        <dt>Wind</dt>
        <dd className={ratedGust ? undefined : styles.rated}>
          {formatNumber(c.wind_sustained_mph, 'mph')}
        </dd>
        <dt>Gust</dt>
        <dd className={ratedGust ? styles.rated : undefined}>
          {formatNumber(c.wind_gust_mph, 'mph')}
        </dd>
        <dt>Rain</dt>
        <dd>{formatRate(c.rain_in_per_hr)}</dd>
        <dt>Snow</dt>
        <dd>{formatRate(c.snow_in_per_hr)}</dd>
      </dl>
      <LevelTag level={c.level} />
      <p className={styles.detailsReason}>{c.reason}</p>
    </div>
  )
}
