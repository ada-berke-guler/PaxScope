import { useMemo } from 'react'
import { useSearchParams } from 'react-router'
import type { FlightFilters } from '../api/client'
import { parseSearch, toSearch, type Sort } from '../utils/searchState'

/** Filters, sorting, page number and the opened flight, stored in the URL. Back and Forward undo and redo changes. */
export function useFilters() {
  const [search, setSearch] = useSearchParams()
  const state = useMemo(() => parseSearch(search), [search])

  return {
    ...state,
    isDefault: toSearch({ ...state, flight: undefined }).size === 0,
    // Other filters or another order give other results, so both go back to page 1.
    setFilters: (changes: Partial<FlightFilters>) =>
      setSearch(toSearch({ ...state, filters: { ...state.filters, ...changes }, page: 1 })),
    setSort: (sort: Sort) => setSearch(toSearch({ ...state, sort, page: 1 })),
    setPage: (page: number, options?: { replace?: boolean }) =>
      setSearch(toSearch({ ...state, page }), options),
    /** Opens the similar flights of this flight, undefined closes them */
    setFlight: (flight: number | undefined) => setSearch(toSearch({ ...state, flight })),
    reset: () => setSearch({}),
  }
}
