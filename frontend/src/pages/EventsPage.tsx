import { useCallback, useEffect, useState } from 'react'
import { eventsApi, type SearchFilters } from '../api/endpoints'
import type { Event } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { AdminControls } from '../components/AdminControls'
import { BookForm } from '../components/BookForm'
import { ErrorMessage, errorText } from '../components/ErrorMessage'
import { EventCard } from '../components/EventCard'
import { EventForm } from '../components/EventForm'
import { SearchBar } from '../components/SearchBar'
import { buttonClass } from '../components/ui'

export function EventsPage() {
  const [events, setEvents] = useState<Event[] | null>(null)
  const { user } = useAuth()
  // undefined: no form open; null: creating; an Event: editing it.
  const [editing, setEditing] = useState<Event | null | undefined>(undefined)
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
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-2xl font-semibold">Upcoming events</h1>
        {user?.is_admin && (
          <button type="button" onClick={() => setEditing(null)} className={buttonClass}>New event</button>
        )}
      </div>
      {user?.is_admin && editing !== undefined && (
        <EventForm
          key={editing?.id ?? 'new'}
          event={editing ?? undefined}
          onClose={() => setEditing(undefined)}
          onSaved={() => {
            setEditing(undefined)
            void load()
          }}
        />
      )}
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
            {user?.is_admin && (
              <AdminControls
                event={event}
                onEdit={() => {
                  setEditing(event)
                  window.scrollTo({ top: 0, behavior: 'smooth' })
                }}
                onChanged={load}
              />
            )}
          </EventCard>
        ))}
      </div>
    </section>
  )
}
