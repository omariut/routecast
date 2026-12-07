import { useEffect, useId, useState } from 'react'

import { usePlaceSearch } from '../../api/queries'
import type { Place } from '../../api/types'
import styles from './TripForm.module.css'

const DEBOUNCE_MS = 250

interface Props {
  label: string
  value: Place | null
  onChange: (place: Place | null) => void
  error?: string
  placeholder?: string
}

function useDebounced(value: string, delay: number): string {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(value), delay)
    return () => window.clearTimeout(timer)
  }, [value, delay])
  return debounced
}

export function PlaceInput({ label, value, onChange, error, placeholder }: Props) {
  const id = useId()
  const [text, setText] = useState(value?.label ?? '')
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const query = useDebounced(text, DEBOUNCE_MS)
  const search = usePlaceSearch(open && text !== value?.label ? query : '')
  const places = search.data?.places ?? []

  const [shown, setShown] = useState(value)
  if (value !== shown) {
    setShown(value)
    setText(value?.label ?? '')
  }

  const choose = (place: Place) => {
    onChange(place)
    setText(place.label)
    setOpen(false)
  }

  const onKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (!open || places.length === 0) return
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setActive((i) => (i + 1) % places.length)
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActive((i) => (i - 1 + places.length) % places.length)
    } else if (event.key === 'Enter') {
      event.preventDefault()
      const place = places[active]
      if (place) choose(place)
    } else if (event.key === 'Escape') {
      setOpen(false)
    }
  }

  const showList = open && text.trim().length >= 2 && text !== value?.label
  const listId = `${id}-list`

  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      <div className={styles.combo}>
        <input
          id={id}
          className={styles.input}
          role="combobox"
          aria-expanded={showList}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={showList && places[active] ? `${id}-opt-${active}` : undefined}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? `${id}-error` : undefined}
          autoComplete="off"
          placeholder={placeholder}
          value={text}
          onChange={(event) => {
            setText(event.target.value)
            setOpen(true)
            setActive(0)
            if (value) onChange(null)
          }}
          onFocus={() => setOpen(true)}
          onBlur={() => window.setTimeout(() => setOpen(false), 120)}
          onKeyDown={onKeyDown}
        />
        {showList && (
          <ul id={listId} role="listbox" className={styles.listbox}>
            {search.isFetching && places.length === 0 && (
              <li className={styles.listNote}>Searching…</li>
            )}
            {search.isError && <li className={styles.listNote}>Suggestions are unavailable.</li>}
            {!search.isFetching && search.isSuccess && places.length === 0 && (
              <li className={styles.listNote}>No places match “{query}”.</li>
            )}
            {places.map((place, i) => (
              <li
                key={`${place.label}-${place.position.join(',')}`}
                id={`${id}-opt-${i}`}
                role="option"
                aria-selected={i === active}
                className={styles.option}
                onMouseDown={(event) => {
                  event.preventDefault()
                  choose(place)
                }}
                onMouseEnter={() => setActive(i)}
              >
                {place.label}
              </li>
            ))}
          </ul>
        )}
      </div>
      {error && (
        <p id={`${id}-error`} className={styles.error}>
          {error}
        </p>
      )}
    </div>
  )
}
