import type { Event } from '../api/types'

// Placeholder so the tests compile; the real form comes with the green step.
export function BookForm(_props: { event: Event; now: Date; onBooked?: () => void }) {
  return (
    <form>
      <input aria-label="Tickets" type="number" />
      <button type="submit">Book</button>
    </form>
  )
}
