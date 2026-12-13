export const CATEGORIES = ['concert', 'conference', 'sports', 'theatre'] as const
export type Category = (typeof CATEGORIES)[number]

export interface User {
  id: number
  email: string
  is_admin: boolean
}

export interface LoginResponse {
  access_token: string
  token_type: string
  user: User
}

export interface Event {
  id: number
  code: string
  name: string
  venue: string
  category: Category
  starts_at: string
  ticket_price: string
  seats_available: number
}

export interface EventSummary {
  id: number
  code: string
  name: string
  venue: string
  starts_at: string
}

export interface Booking {
  id: number
  tickets: number
  total_price: string
  booked_at: string
  status: 'confirmed' | 'cancelled'
  event: EventSummary
}
