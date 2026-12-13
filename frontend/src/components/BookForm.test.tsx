import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { makeEvent, NOW } from '../test/fixtures'
import { BookForm } from './BookForm'

function renderForm(overrides: Parameters<typeof makeEvent>[0]) {
  render(<BookForm event={makeEvent(overrides)} now={NOW} />)
  return {
    button: screen.getByRole('button', { name: /book/i }),
    tickets: screen.getByLabelText(/tickets/i),
  }
}

describe('BookForm', () => {
  it('is enabled for an upcoming event with seats left', () => {
    const { button, tickets } = renderForm({ seats_available: 5 })

    expect(button).toBeEnabled()
    expect(tickets).toBeEnabled()
  })

  it('is disabled and says sold out when no seats are left', () => {
    const { button, tickets } = renderForm({ seats_available: 0 })

    expect(button).toBeDisabled()
    expect(tickets).toBeDisabled()
    expect(screen.getByText(/sold out/i)).toBeInTheDocument()
  })

  it.each([
    ['starting right now', NOW.toISOString()],
    ['already started', '2026-12-31T19:30:00Z'],
  ])('is disabled when the event is %s', (_label, startsAt) => {
    const { button, tickets } = renderForm({ starts_at: startsAt })

    expect(button).toBeDisabled()
    expect(tickets).toBeDisabled()
    expect(screen.getByText(/already started/i)).toBeInTheDocument()
  })
})
