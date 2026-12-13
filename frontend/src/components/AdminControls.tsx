import { useState, type FormEvent } from 'react'
import { eventsApi } from '../api/endpoints'
import type { Event } from '../api/types'
import { ErrorMessage, errorText } from './ErrorMessage'
import { dangerButtonClass, inputClass, secondaryButtonClass } from './ui'

export function AdminControls({ event, onEdit, onChanged }: { event: Event; onEdit: () => void; onChanged: () => void }) {
  const [seats, setSeats] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function run(action: () => Promise<unknown>) {
    setError(null)
    setBusy(true)
    try {
      await action()
      onChanged()
    } catch (err) {
      setError(errorText(err))
    } finally {
      setBusy(false)
    }
  }

  function addSeats(e: FormEvent) {
    e.preventDefault()
    void run(async () => {
      await eventsApi.addSeats(event.id, Number(seats))
      setSeats('')
    })
  }

  function remove() {
    if (!window.confirm(`Delete ${event.code} (${event.name})? This cannot be undone.`)) return
    void run(() => eventsApi.remove(event.id))
  }

  return (
    <div className="mt-3 space-y-2 rounded-md bg-amber-50 p-2">
      <p className="text-xs font-medium uppercase tracking-wide text-amber-800">Admin</p>
      <form onSubmit={addSeats} className="flex gap-2">
        <label htmlFor={`add-seats-${event.id}`} className="sr-only">Seats to add</label>
        <input id={`add-seats-${event.id}`} type="number" min={1} step={1} required placeholder="Seats"
          className={`${inputClass} w-24`} value={seats} onChange={(e) => setSeats(e.target.value)} />
        <button type="submit" disabled={busy} className={secondaryButtonClass}>Add seats</button>
      </form>
      <div className="flex gap-2">
        <button type="button" onClick={onEdit} disabled={busy} className={secondaryButtonClass}>Edit</button>
        <button type="button" onClick={remove} disabled={busy} className={dangerButtonClass}>Delete</button>
      </div>
      <ErrorMessage message={error} />
    </div>
  )
}
