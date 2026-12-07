import { useState } from 'react'

import type { Interval, Place, TripInput } from '../../api/types'
import { localInputToUtc, timeZoneLabel, toLocalInputValue } from '../../lib/format'
import { IntervalControl } from './IntervalControl'
import { PlaceInput } from './PlaceInput'
import styles from './TripForm.module.css'

interface Props {
  initial: TripInput | null
  interval: Interval
  busy: boolean
  serverErrors: Record<string, string>
  onSubmit: (trip: TripInput, interval: Interval) => void
  onCancel?: () => void
}

function defaultDeparture(): string {
  const next = new Date()
  next.setHours(next.getHours() + 1, 0, 0, 0)
  return toLocalInputValue(next)
}

/** Server field names can be nested ("origin.position"); show them on the top field. */
function fieldError(errors: Record<string, string>, field: string): string | undefined {
  const key = Object.keys(errors).find((k) => k === field || k.startsWith(`${field}.`))
  return key ? errors[key] : undefined
}

export function TripForm({ initial, interval, busy, serverErrors, onSubmit, onCancel }: Props) {
  const [origin, setOrigin] = useState<Place | null>(initial?.origin ?? null)
  const [destination, setDestination] = useState<Place | null>(initial?.destination ?? null)
  const [departure, setDeparture] = useState(
    initial ? toLocalInputValue(new Date(initial.departure_at)) : defaultDeparture(),
  )
  const [load, setLoad] = useState(initial ? String(initial.load_lb) : '')
  const [every, setEvery] = useState<Interval>(interval)
  const [localErrors, setLocalErrors] = useState<Record<string, string>>({})

  const errors = { ...serverErrors, ...localErrors }

  const submit = (event: React.FormEvent) => {
    event.preventDefault()
    const found: Record<string, string> = {}
    if (!origin) found.origin = 'Choose the origin from the suggestions.'
    if (!destination) found.destination = 'Choose the destination from the suggestions.'
    if (!departure) found.departure_at = 'Enter a departure date and time.'
    if (load.trim() === '' || !Number.isInteger(Number(load)))
      found.load_lb = 'Enter the load in whole pounds, 0 to 80,000.'
    setLocalErrors(found)
    if (Object.keys(found).length > 0 || !origin || !destination) return
    onSubmit(
      {
        origin,
        destination,
        departure_at: localInputToUtc(departure),
        load_lb: Number(load),
      },
      every,
    )
  }

  const zone = timeZoneLabel(departure ? new Date(departure) : undefined)

  return (
    <form className={styles.form} onSubmit={submit} noValidate>
      <PlaceInput
        label="Origin"
        value={origin}
        onChange={setOrigin}
        error={fieldError(errors, 'origin')}
        placeholder="City or address"
      />
      <PlaceInput
        label="Destination"
        value={destination}
        onChange={setDestination}
        error={fieldError(errors, 'destination')}
        placeholder="City or address"
      />
      <div className={styles.row}>
        <div className={styles.field}>
          <label htmlFor="departure" className={styles.label}>
            Departure <span className={styles.hint}>({zone})</span>
          </label>
          <input
            id="departure"
            type="datetime-local"
            className={styles.input}
            value={departure}
            onChange={(event) => setDeparture(event.target.value)}
            aria-invalid={Boolean(fieldError(errors, 'departure_at'))}
          />
          {fieldError(errors, 'departure_at') && (
            <p className={styles.error}>{fieldError(errors, 'departure_at')}</p>
          )}
        </div>
        <div className={styles.field}>
          <label htmlFor="load" className={styles.label}>
            Load <span className={styles.hint}>(lb)</span>
          </label>
          <input
            id="load"
            type="number"
            inputMode="numeric"
            min={0}
            max={80000}
            step={500}
            className={styles.input}
            placeholder="42000"
            value={load}
            onChange={(event) => setLoad(event.target.value)}
            aria-invalid={Boolean(fieldError(errors, 'load_lb'))}
          />
          {fieldError(errors, 'load_lb') && (
            <p className={styles.error}>{fieldError(errors, 'load_lb')}</p>
          )}
        </div>
      </div>
      <IntervalControl value={every} onChange={setEvery} />
      <div className={styles.actions}>
        <button type="submit" className={styles.primary} disabled={busy}>
          {busy ? 'Finding routes…' : 'Find routes'}
        </button>
        {onCancel && (
          <button type="button" className={styles.secondary} onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
    </form>
  )
}
