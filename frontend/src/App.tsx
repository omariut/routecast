import { useCallback, useEffect, useState } from 'react'

import { ApiError } from './api/client'
import { useHeatmap, usePlanTrip } from './api/queries'
import type { Interval, TripInput } from './api/types'
import styles from './App.module.css'
import { Legend } from './features/map/Legend'
import { MapView } from './features/map/MapView'
import { CheckpointDetails } from './features/results/CheckpointDetails'
import { Results } from './features/results/Results'
import { HourSlider } from './features/slider/HourSlider'
import { IntervalControl } from './features/trip-form/IntervalControl'
import { TripForm } from './features/trip-form/TripForm'
import { hourStore } from './lib/hourStore'

type Selection = { route: string; index: number } | null

export default function App() {
  const [trip, setTrip] = useState<TripInput | null>(null)
  const [interval, setInterval] = useState<Interval>(50)
  const [editing, setEditing] = useState(true)
  const [selectedRoute, setSelectedRoute] = useState<string | null>(null)
  const [selectedCheckpoint, setSelectedCheckpoint] = useState<Selection>(null)

  const plan = usePlanTrip(trip, interval)
  const planData = plan.isError ? null : (plan.data ?? null)
  const heatmap = useHeatmap(trip, plan.isSuccess && !plan.isPlaceholderData)

  // A new result: lead with the recommended route and close the form.
  const [shownPlan, setShownPlan] = useState(planData)
  if (planData !== shownPlan) {
    setShownPlan(planData)
    if (planData) {
      setSelectedRoute(planData.recommended_route_id ?? planData.least_bad_route_id)
      setSelectedCheckpoint(null)
      setEditing(false)
    }
  }

  useEffect(() => {
    hourStore.set(0)
  }, [trip])

  const submit = (next: TripInput, every: Interval) => {
    setTrip(next)
    setInterval(every)
  }

  const selectCheckpoint = useCallback((route: string, index: number) => {
    setSelectedRoute(route)
    setSelectedCheckpoint({ route, index })
  }, [])
  const closePopup = useCallback(() => setSelectedCheckpoint(null), [])

  const error = plan.error instanceof ApiError ? plan.error : null
  const errorMessage = plan.isError ? (error?.message ?? 'Something went wrong. Try again.') : null
  const showForm = editing || !planData
  const selectedPlan = planData?.routes.find((r) => r.id === selectedCheckpoint?.route)
  const checkpoint = selectedPlan?.checkpoints[selectedCheckpoint?.index ?? -1]

  return (
    <div className={styles.app}>
      <aside className={styles.panel}>
        <header className={styles.brand}>
          <h1 className={styles.wordmark}>RouteCast</h1>
          <p className={styles.tagline}>Weather-aware truck routing</p>
        </header>

        {showForm && (
          <section className={styles.formSection} aria-label="Trip">
            {!trip && (
              <p className={styles.intro}>
                Plan a truck route and see the weather it will drive through.
              </p>
            )}
            <TripForm
              key={trip ? JSON.stringify(trip) : 'new'}
              initial={trip}
              interval={interval}
              busy={plan.isFetching}
              serverErrors={error?.fields ?? {}}
              onSubmit={submit}
              onCancel={planData ? () => setEditing(false) : undefined}
            />
            {errorMessage && (
              <p className={styles.error} role="alert">
                {errorMessage}
              </p>
            )}
          </section>
        )}

        {plan.isFetching && !planData && (
          <div className={styles.skeletons} aria-label="Finding routes" role="status">
            {[0, 1, 2].map((i) => (
              <div key={i} className={styles.skeleton} />
            ))}
          </div>
        )}

        {!showForm && planData && trip && (
          <Results
            trip={trip}
            plan={planData}
            refreshing={plan.isFetching}
            intervalControl={
              <IntervalControl value={interval} onChange={setInterval} disabled={plan.isFetching} />
            }
            selectedRoute={selectedRoute}
            selectedCheckpoint={
              selectedCheckpoint?.route === selectedRoute ? selectedCheckpoint.index : null
            }
            onEdit={() => setEditing(true)}
            onSelectRoute={setSelectedRoute}
            onSelectCheckpoint={selectCheckpoint}
          />
        )}
      </aside>

      <main className={styles.mapArea}>
        <MapView
          plan={planData}
          heatmap={heatmap.data ?? null}
          selectedRoute={selectedRoute}
          selectedCheckpoint={selectedCheckpoint}
          onSelectCheckpoint={selectCheckpoint}
          onClosePopup={closePopup}
          popup={
            checkpoint && selectedCheckpoint ? (
              <CheckpointDetails
                routeId={selectedCheckpoint.route}
                checkpoint={checkpoint}
                onClose={closePopup}
              />
            ) : null
          }
        />
        <Legend
          heatmap={heatmap.data ?? null}
          heatmapLoading={heatmap.isFetching}
          heatmapError={heatmap.isError ? 'Heatmap temporarily unavailable.' : null}
        />
        {planData && trip && <HourSlider departureAt={trip.departure_at} />}
      </main>
    </div>
  )
}
