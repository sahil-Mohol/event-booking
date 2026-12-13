import { useCallback, useEffect, useState } from 'react'
import { eventsApi } from '../api/endpoints'
import type { Event } from '../api/types'
import { BookForm } from '../components/BookForm'
import { ErrorMessage, errorText } from '../components/ErrorMessage'
import { EventCard } from '../components/EventCard'

export function EventsPage() {
  const [events, setEvents] = useState<Event[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setError(null)
    try {
      setEvents(await eventsApi.upcoming())
    } catch (err) {
      setError(errorText(err))
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold">Upcoming events</h1>
      <ErrorMessage message={error} />
      {events === null && !error && <p className="text-slate-500">Loading…</p>}
      {events?.length === 0 && <p className="text-slate-500">No upcoming events.</p>}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {events?.map((event) => (
          <EventCard key={event.id} event={event}>
            <BookForm event={event} now={new Date()} onBooked={load} />
          </EventCard>
        ))}
      </div>
    </section>
  )
}
