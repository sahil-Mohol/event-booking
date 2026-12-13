import type { Booking, Event } from '../api/types'

export const NOW = new Date('2027-01-01T12:00:00Z')

export function makeEvent(overrides: Partial<Event> = {}): Event {
  return {
    id: 1,
    code: 'EVT-001',
    name: 'Rock Night',
    venue: 'Town Hall',
    category: 'concert',
    starts_at: '2027-01-31T19:30:00Z',
    ticket_price: '499.00',
    seats_available: 100,
    ...overrides,
  }
}

export function makeBooking(overrides: Partial<Booking> = {}): Booking {
  const event = makeEvent()
  return {
    id: 7,
    tickets: 2,
    total_price: '998.00',
    booked_at: '2027-01-01T10:00:00Z',
    status: 'confirmed',
    event: { id: event.id, code: event.code, name: event.name, venue: event.venue, starts_at: event.starts_at },
    ...overrides,
  }
}
