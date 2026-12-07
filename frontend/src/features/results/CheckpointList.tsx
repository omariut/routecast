import { useEffect, useRef } from 'react'

import type { RoutePlan } from '../../api/types'
import { formatNumber, formatTimeShort, timeZoneLabel } from '../../lib/format'
import { LevelTag } from './LevelTag'
import styles from './Results.module.css'

interface Props {
  route: RoutePlan
  selectedIndex: number | null
  onSelect: (index: number) => void
}

export function CheckpointList({ route, selectedIndex, onSelect }: Props) {
  const selectedRow = useRef<HTMLTableRowElement>(null)
  useEffect(() => {
    selectedRow.current?.scrollIntoView({ block: 'nearest' })
  }, [selectedIndex])

  return (
    <section className={styles.checkpoints} aria-label={`Checkpoints on Route ${route.id}`}>
      <h3 className={styles.sectionTitle}>Checkpoints on Route {route.id}</h3>
      <div className={styles.tableWrap}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col">Mile</th>
              <th scope="col">Arrives ({timeZoneLabel()})</th>
              <th scope="col">Wind / gust mph</th>
              <th scope="col">Rain / snow in/h</th>
              <th scope="col">Level</th>
            </tr>
          </thead>
          <tbody>
            {route.checkpoints.map((c) => {
              const ratedGust = c.wind_mph !== null && c.wind_mph === c.wind_gust_mph
              const active = c.index === selectedIndex
              return (
                <tr
                  key={c.index}
                  ref={active ? selectedRow : undefined}
                  data-selected={active}
                  tabIndex={0}
                  onClick={() => onSelect(c.index)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' || event.key === ' ') {
                      event.preventDefault()
                      onSelect(c.index)
                    }
                  }}
                  title={c.reason}
                >
                  <td className={styles.num}>{Math.round(c.mile)}</td>
                  <td>{formatTimeShort(c.eta)}</td>
                  <td className={styles.num}>
                    <span className={ratedGust ? undefined : styles.rated}>
                      {formatNumber(c.wind_sustained_mph, '')}
                    </span>
                    {' / '}
                    <span className={ratedGust ? styles.rated : undefined}>
                      {formatNumber(c.wind_gust_mph, '')}
                    </span>
                  </td>
                  <td className={styles.num}>
                    {c.rain_in_per_hr === null ? '?' : c.rain_in_per_hr.toFixed(2)} /{' '}
                    {c.snow_in_per_hr === null ? '?' : c.snow_in_per_hr.toFixed(2)}
                  </td>
                  <td>
                    <LevelTag level={c.level} />
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <p className={styles.meta}>Bold wind value is the one rated.</p>
    </section>
  )
}
