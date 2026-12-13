import { useState, type FormEvent } from 'react'
import { eventsApi } from '../api/endpoints'
import { CATEGORIES, type Event } from '../api/types'
import { toLocalInputValue } from '../lib/format'
import { ErrorMessage, errorText } from './ErrorMessage'
import { buttonClass, inputClass, labelClass, secondaryButtonClass } from './ui'

/** Create form when `event` is undefined, edit form otherwise. Seats are only set on create. */
export function EventForm({ event, onSaved, onClose }: { event?: Event; onSaved: () => void; onClose: () => void }) {
  const [values, setValues] = useState({
    code: event?.code ?? '',
    name: event?.name ?? '',
    venue: event?.venue ?? '',
    category: event?.category ?? CATEGORIES[0],
    starts_at: event ? toLocalInputValue(event.starts_at) : '',
    ticket_price: event?.ticket_price ?? '',
    seats_available: '',
  })
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  function field(key: keyof typeof values) {
    return {
      id: `event-${key}`,
      value: values[key],
      required: true,
      className: inputClass,
      onChange: (e: { target: { value: string } }) => setValues({ ...values, [key]: e.target.value }),
    }
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setBusy(true)
    const input = {
      code: values.code,
      name: values.name,
      venue: values.venue,
      category: values.category,
      // datetime-local is local time without an offset; the API needs one.
      starts_at: new Date(values.starts_at).toISOString(),
      ticket_price: values.ticket_price,
    }
    try {
      if (event) await eventsApi.update(event.id, input)
      else await eventsApi.create({ ...input, seats_available: Number(values.seats_available) })
      onSaved()
    } catch (err) {
      setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-3 rounded-lg border border-indigo-200 bg-white p-4 shadow-sm">
      <h2 className="font-semibold">{event ? `Edit ${event.code}` : 'New event'}</h2>
      <ErrorMessage message={error} />
      <div className="grid gap-3 sm:grid-cols-2">
        <div><label htmlFor="event-code" className={labelClass}>Code</label><input maxLength={50} {...field('code')} /></div>
        <div><label htmlFor="event-name" className={labelClass}>Name</label><input maxLength={200} {...field('name')} /></div>
        <div><label htmlFor="event-venue" className={labelClass}>Venue</label><input maxLength={200} {...field('venue')} /></div>
        <div>
          <label htmlFor="event-category" className={labelClass}>Category</label>
          <select {...field('category')}>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div><label htmlFor="event-starts_at" className={labelClass}>Starts at</label><input type="datetime-local" {...field('starts_at')} /></div>
        <div><label htmlFor="event-ticket_price" className={labelClass}>Ticket price</label><input type="number" min={0} step="0.01" {...field('ticket_price')} /></div>
        {!event && (
          <div><label htmlFor="event-seats_available" className={labelClass}>Seats</label><input type="number" min={1} step={1} {...field('seats_available')} /></div>
        )}
      </div>
      <div className="flex gap-2">
        <button type="submit" disabled={busy} className={buttonClass}>{event ? 'Save changes' : 'Create event'}</button>
        <button type="button" onClick={onClose} className={secondaryButtonClass}>Close</button>
      </div>
    </form>
  )
}
