import type { Booking, Event } from '../api/types'

export function hasStarted(startsAt: string, now: Date): boolean {
  return new Date(startsAt).getTime() <= now.getTime()
}

/** Why an event can't be booked right now, or null if it can. */
export function bookingBlockedReason(event: Event, now: Date): string | null {
  if (hasStarted(event.starts_at, now)) return 'This event has already started.'
  if (event.seats_available === 0) return 'Sold out.'
  return null
}

/** Why a booking can't be cancelled right now, or null if it can. */
export function cancelBlockedReason(booking: Booking, now: Date): string | null {
  if (booking.status === 'cancelled') return 'Cancelled.'
  if (hasStarted(booking.event.starts_at, now)) return 'The event has already started.'
  return null
}
