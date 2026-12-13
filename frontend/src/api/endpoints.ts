import { api } from './client'
import type { Booking, Event, LoginResponse, User } from './types'

export interface EventInput {
  code: string
  name: string
  venue: string
  category: string
  starts_at: string
  ticket_price: string
}

export type SearchFilters = Partial<
  Record<'name' | 'venue' | 'category' | 'date_from' | 'date_to' | 'min_price' | 'max_price', string>
>

export const authApi = {
  register: (email: string, password: string) =>
    api<User>('/api/auth/register', { method: 'POST', body: { email, password } }),
  login: (email: string, password: string) =>
    api<LoginResponse>('/api/auth/login', { method: 'POST', body: { email, password } }),
}

export const eventsApi = {
  upcoming: () => api<Event[]>('/api/events'),
  search: (filters: SearchFilters) => {
    const params = new URLSearchParams()
    for (const [key, value] of Object.entries(filters)) {
      if (value?.trim()) params.set(key, value.trim())
    }
    return api<Event[]>(`/api/events/search?${params}`)
  },
  create: (input: EventInput & { seats_available: number }) =>
    api<Event>('/api/events', { method: 'POST', body: input }),
  update: (id: number, input: EventInput) =>
    api<Event>(`/api/events/${id}`, { method: 'PUT', body: input }),
  remove: (id: number) => api<void>(`/api/events/${id}`, { method: 'DELETE' }),
  addSeats: (id: number, seats: number) =>
    api<Event>(`/api/events/${id}/add-seats`, { method: 'POST', body: { seats } }),
  book: (id: number, tickets: number) =>
    api<Booking>(`/api/events/${id}/book`, { method: 'POST', body: { tickets } }),
}

export const bookingsApi = {
  mine: () => api<Booking[]>('/api/bookings/me'),
  cancel: (id: number) => api<Booking>(`/api/bookings/${id}/cancel`, { method: 'POST' }),
}
