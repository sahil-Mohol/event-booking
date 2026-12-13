import { useCallback, useEffect, useState } from 'react'
import { bookingsApi } from '../api/endpoints'
import type { Booking } from '../api/types'
import { BookingRow } from '../components/BookingRow'
import { ErrorMessage, errorText } from '../components/ErrorMessage'

export function MyBookingsPage() {
  const [bookings, setBookings] = useState<Booking[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setError(null)
    try {
      setBookings(await bookingsApi.mine())
    } catch (err) {
      setError(errorText(err))
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold">My bookings</h1>
      <ErrorMessage message={error} />
      {bookings === null && !error && <p className="text-slate-500">Loading…</p>}
      {bookings?.length === 0 && <p className="text-slate-500">You have no bookings yet.</p>}
      <ul className="space-y-3">
        {bookings?.map((booking) => (
          <BookingRow key={booking.id} booking={booking} now={new Date()} onCancelled={load} />
        ))}
      </ul>
    </section>
  )
}
