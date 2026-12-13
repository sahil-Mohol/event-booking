import type { ReactNode } from 'react'
import type { Event } from '../api/types'
import { formatDateTime, formatPrice } from '../lib/format'

export function EventCard({ event, children }: { event: Event; children?: ReactNode }) {
  return (
    <article className="flex flex-col rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-start justify-between gap-2">
        <h2 className="font-semibold">{event.name}</h2>
        <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium capitalize text-slate-700">
          {event.category}
        </span>
      </div>
      <p className="text-xs text-slate-500">{event.code}</p>
      <dl className="mt-3 space-y-1 text-sm text-slate-700">
        <div><dt className="inline text-slate-500">When: </dt><dd className="inline">{formatDateTime(event.starts_at)}</dd></div>
        <div><dt className="inline text-slate-500">Where: </dt><dd className="inline">{event.venue}</dd></div>
        <div><dt className="inline text-slate-500">Price: </dt><dd className="inline">{formatPrice(event.ticket_price)}</dd></div>
        <div>
          <dt className="inline text-slate-500">Seats left: </dt>
          <dd className={`inline ${event.seats_available === 0 ? 'font-medium text-red-600' : ''}`}>
            {event.seats_available === 0 ? 'Sold out' : event.seats_available}
          </dd>
        </div>
      </dl>
      {children && <div className="mt-4 border-t border-slate-100 pt-3">{children}</div>}
    </article>
  )
}
