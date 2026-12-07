import type { HeatmapResponse } from '../../api/types'
import { LEVELS, LEVEL_LABEL, levelColor } from '../../lib/levels'
import styles from './Map.module.css'

interface Props {
  heatmap: HeatmapResponse | null
  heatmapLoading: boolean
  heatmapError: string | null
}

export function Legend({ heatmap, heatmapLoading, heatmapError }: Props) {
  let status: string | null = null
  if (heatmapLoading) status = 'Loading weather heatmap…'
  else if (heatmapError) status = heatmapError
  else if (heatmap?.status === 'unavailable') status = heatmap.message

  return (
    <aside className={styles.legend} aria-label="Legend">
      <p className={styles.legendTitle}>Weather risk</p>
      <ul className={styles.legendList}>
        {LEVELS.map((level) => (
          <li key={level}>
            <span className={styles.legendSwatch} style={{ background: levelColor(level) }} />
            {LEVEL_LABEL[level]}
          </li>
        ))}
        <li>
          <span className={`${styles.legendSwatch} ${styles.legendUnknown}`} />
          Unknown
        </li>
      </ul>
      {status && <p className={styles.legendStatus}>{status}</p>}
    </aside>
  )
}
