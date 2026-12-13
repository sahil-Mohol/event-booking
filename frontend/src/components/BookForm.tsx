import { useState, type FormEvent } from 'react'
import { eventsApi } from '../api/endpoints'
import type { Event } from '../api/types'
import { bookingBlockedReason } from '../lib/rules'
import { formatPrice } from '../lib/format'
import { ErrorMessage, errorText } from './ErrorMessage'
import { buttonClass, inputClass } from './ui'

export function BookForm({ event, now, onBooked }: { event: Event; now: Date; onBooked?: () => void }) {
  const [tickets, setTickets] = useState('1')
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const blocked = bookingBlockedReason(event, now)
  const inputId = `tickets-${event.id}`

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setSuccess(null)
    setBusy(true)
    try {
      const booking = await eventsApi.book(event.id, Number(tickets))
      setSuccess(`Booked ${booking.tickets} ticket(s), total ${formatPrice(booking.total_price)}.`)
      setTickets('1')
      onBooked?.()
    } catch (err) {
      setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-2">
      <div className="flex items-end gap-2">
        <div className="w-24">
          <label htmlFor={inputId} className="block text-xs font-medium text-slate-600">Tickets</label>
          <input id={inputId} type="number" min={1} step={1} max={event.seats_available || undefined}
            required disabled={blocked !== null || busy} className={inputClass}
            value={tickets} onChange={(e) => setTickets(e.target.value)} />
        </div>
        <button type="submit" disabled={blocked !== null || busy} className={buttonClass}>Book</button>
      </div>
      {blocked && <p className="text-sm text-slate-500">{blocked}</p>}
      {success && <p role="status" className="text-sm text-green-700">{success}</p>}
      <ErrorMessage message={error} />
    </form>
  )
}
