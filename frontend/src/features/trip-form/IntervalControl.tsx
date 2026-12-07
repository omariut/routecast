import type { Interval } from '../../api/types'
import styles from './TripForm.module.css'

const INTERVALS: Interval[] = [10, 25, 50]

interface Props {
  value: Interval
  onChange: (value: Interval) => void
  disabled?: boolean
}

export function IntervalControl({ value, onChange, disabled }: Props) {
  return (
    <fieldset className={styles.segmented} disabled={disabled}>
      <legend className={styles.label}>Checkpoint every</legend>
      <div className={styles.segments}>
        {INTERVALS.map((miles) => (
          <label key={miles} className={styles.segment} data-checked={miles === value}>
            <input
              type="radio"
              name="interval"
              value={miles}
              checked={miles === value}
              onChange={() => onChange(miles)}
              className="visually-hidden"
            />
            {miles} mi
          </label>
        ))}
      </div>
    </fieldset>
  )
}
