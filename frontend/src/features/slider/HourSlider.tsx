import { formatDateTime, hourLabel } from '../../lib/format'
import { hourStore, useHour } from '../../lib/hourStore'
import styles from './HourSlider.module.css'

const MAX_HOUR = 48
const PAGE_STEP = 6

interface Props {
  departureAt: string
}

export function HourSlider({ departureAt }: Props) {
  const hour = useHour()
  const at = new Date(new Date(departureAt).getTime() + hour * 3_600_000).toISOString()

  const onKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'PageUp' || event.key === 'PageDown') {
      event.preventDefault()
      const step = event.key === 'PageUp' ? PAGE_STEP : -PAGE_STEP
      hourStore.set(Math.min(MAX_HOUR, Math.max(0, hour + step)))
    }
  }

  return (
    <div className={styles.slider}>
      <div className={styles.readout}>
        <label htmlFor="hour" className={styles.label}>
          Forecast hour
        </label>
        <output htmlFor="hour" className={styles.value}>
          <strong>{hourLabel(hour)}</strong> {formatDateTime(at)}
        </output>
      </div>
      <input
        id="hour"
        type="range"
        min={0}
        max={MAX_HOUR}
        step={1}
        value={hour}
        onChange={(event) => hourStore.set(Number(event.target.value))}
        onKeyDown={onKeyDown}
        className={styles.range}
        aria-valuetext={`${hourLabel(hour)}, ${formatDateTime(at)}`}
      />
      <div className={styles.ticks} aria-hidden>
        {[0, 12, 24, 36, 48].map((h) => (
          <span key={h}>{h === 0 ? '0' : `${h} h`}</span>
        ))}
      </div>
    </div>
  )
}
