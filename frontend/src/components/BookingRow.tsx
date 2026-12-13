import { useState } from 'react'
import { bookingsApi } from '../api/endpoints'
import type { Booking } from '../api/types'
import { formatDateTime, formatPrice } from '../lib/format'
import { cancelBlockedReason } from '../lib/rules'
import { ErrorMessage, errorText } from './ErrorMessage'
import { dangerButtonClass } from './ui'

export function BookingRow({ booking, now, onCancelled }: { booking: Booking; now: Date; onCancelled?: () => void }) {
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const blocked = cancelBlockedReason(booking, now)
  const cancelled = booking.status === 'cancelled'

  async function cancel() {
    setError(null)
    setBusy(true)
    try {
      await bookingsApi.cancel(booking.id)
      onCancelled?.()
    } catch (err) {
      setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <li className={`rounded-lg border border-slate-200 bg-white p-4 shadow-sm ${cancelled ? 'opacity-70' : ''}`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="font-semibold">{booking.event.name}</h2>
            <span className={`rounded px-2 py-0.5 text-xs font-medium ${cancelled ? 'bg-slate-100 text-slate-600' : 'bg-green-100 text-green-800'}`}>
              {booking.status}
            </span>
          </div>
          <p className="text-sm text-slate-600">
            {booking.event.venue} · {formatDateTime(booking.event.starts_at)}
          </p>
          <p className="mt-1 text-sm text-slate-700">
            {booking.tickets} ticket(s) · total {formatPrice(booking.total_price)} · booked {formatDateTime(booking.booked_at)}
          </p>
        </div>
        <div className="text-right">
          <button type="button" onClick={cancel} disabled={blocked !== null || busy} className={dangerButtonClass}>
            Cancel
          </button>
          {blocked && !cancelled && <p className="mt-1 text-xs text-slate-500">{blocked}</p>}
        </div>
      </div>
      <div className="mt-2"><ErrorMessage message={error} /></div>
    </li>
  )
}
