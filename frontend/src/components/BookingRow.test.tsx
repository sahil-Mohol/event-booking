import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { makeBooking, NOW } from '../test/fixtures'
import { BookingRow } from './BookingRow'

function cancelButton(overrides: Parameters<typeof makeBooking>[0]) {
  render(
    <ul>
      <BookingRow booking={makeBooking(overrides)} now={NOW} />
    </ul>,
  )
  return screen.getByRole('button', { name: /cancel/i })
}

const startedEvent = {
  id: 1,
  code: 'EVT-001',
  name: 'Rock Night',
  venue: 'Town Hall',
  starts_at: '2026-12-31T19:30:00Z',
}

describe('BookingRow', () => {
  it('lets the owner cancel a confirmed booking for an upcoming event', () => {
    expect(cancelButton({})).toBeEnabled()
  })

  it('disables Cancel for a booking that is already cancelled', () => {
    expect(cancelButton({ status: 'cancelled' })).toBeDisabled()
  })

  it.each([
    ['starting right now', NOW.toISOString()],
    ['already started', startedEvent.starts_at],
  ])('disables Cancel when the event is %s', (_label, startsAt) => {
    expect(cancelButton({ event: { ...startedEvent, starts_at: startsAt } })).toBeDisabled()
    expect(screen.getByText(/already started/i)).toBeInTheDocument()
  })
})
