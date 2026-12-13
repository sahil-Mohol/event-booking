import { useCallback, useEffect, useState } from 'react'
import { eventsApi, type SearchFilters } from '../api/endpoints'
import type { Event } from '../api/types'
import { BookForm } from '../components/BookForm'
import { ErrorMessage, errorText } from '../components/ErrorMessage'
import { EventCard } from '../components/EventCard'
import { SearchBar } from '../components/SearchBar'

export function EventsPage() {
  const [events, setEvents] = useState<Event[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [filters, setFilters] = useState<SearchFilters>({})
  const filtering = Object.values(filters).some((value) => value?.trim())

  const load = useCallback(async () => {
    setError(null)
    try {
      setEvents(filtering ? await eventsApi.search(filters) : await eventsApi.upcoming())
    } catch (err) {
      setError(errorText(err))
    }
  }, [filters, filtering])

  useEffect(() => {
    void load()
  }, [load])

  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold">Upcoming events</h1>
      <SearchBar onSearch={setFilters} />
      <ErrorMessage message={error} />
      {events === null && !error && <p className="text-slate-500">Loading…</p>}
      {events?.length === 0 && (
        <p className="text-slate-500">{filtering ? 'No events match these filters.' : 'No upcoming events.'}</p>
      )}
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
