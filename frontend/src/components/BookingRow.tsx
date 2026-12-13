import type { Booking } from '../api/types'

// Placeholder so the tests compile; the real row comes with the green step.
export function BookingRow({ booking }: { booking: Booking; now: Date; onCancelled?: () => void }) {
  return (
    <li>
      {booking.event.name}
      <button type="button">Cancel</button>
    </li>
  )
}
