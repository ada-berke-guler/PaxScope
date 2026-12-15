import { act, render, renderHook, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createWrapper } from '../test/wrapper'
import { useFilters } from './useFilters'

function open(search: string) {
  window.history.replaceState(null, '', `/${search}`)
  return renderHook(() => useFilters(), { wrapper: createWrapper() }).result
}

describe('useFilters', () => {
  it('goes back to page 1 when a filter changes, and keeps the rest', () => {
    const result = open('?dep=DUS&sort=total&page=4')
    act(() => result.current.setFilters({ arr: 'AYT' }))
    expect(window.location.search).toBe('?dep=DUS&arr=AYT&sort=total')
    expect(result.current.page).toBe(1)
  })

  it('goes back to page 1 when the order changes', () => {
    const result = open('?dep=DUS&page=4')
    act(() => result.current.setSort({ field: 'total', order: 'desc' }))
    expect(window.location.search).toBe('?dep=DUS&sort=total&order=desc')
  })

  it('keeps the page and the filters when a flight is opened and closed', () => {
    const result = open('?dep=DUS&page=4')
    act(() => result.current.setFlight(12))
    expect(window.location.search).toBe('?dep=DUS&page=4&flight=12')
    act(() => result.current.setFlight(undefined))
    expect(window.location.search).toBe('?dep=DUS&page=4')
  })

  it('resets everything', () => {
    const result = open('?dep=DUS&sort=total&page=4')
    expect(result.current.isDefault).toBe(false)
    act(() => result.current.reset())
    expect(window.location.search).toBe('')
    expect(result.current.isDefault).toBe(true)
  })

  it('does not count an open flight as a filter to reset', () => {
    expect(open('?flight=12').current.isDefault).toBe(true)
  })
})

// React batches everything inside act(), which hides this bug. Real clicks do not wait for React.
describe('two quick changes', () => {
  beforeEach(() => vi.stubGlobal('IS_REACT_ACT_ENVIRONMENT', false))
  afterEach(() => vi.unstubAllGlobals())

  function Buttons() {
    const { filters, setFilters } = useFilters()
    return (
      <>
        <button onClick={() => setFilters({ arr: 'AYT' })}>arrival</button>
        <button onClick={() => setFilters({ carrier: 'AR7' })}>carrier</button>
        <output>{`${filters.arr} ${filters.carrier}`}</output>
      </>
    )
  }

  it('keeps the first one', async () => {
    render(<Buttons />, { wrapper: createWrapper() })
    const [arrival, carrier] = [await screen.findByText('arrival'), screen.getByText('carrier')]
    arrival.click()
    await Promise.resolve() // the browser runs microtasks between two events
    carrier.click()
    await waitFor(() => expect(screen.getByRole('status').textContent).toBe('AYT AR7'))
    expect(window.location.search).toBe('?carrier=AR7&arr=AYT')
  })
})
