/**
 * The state of the page (filters, sorting, page number) lives in the URL, so a copied link
 * opens the same search (A6). These functions translate between the URL and typed values.
 * The names in the URL are the parameter names of the API, except `flight`: the flight whose
 * similar flights are open. It is not a filter, so it stays out of `filters`.
 */
import type { FlightFilters, SortField } from '../api/client'

export interface Sort {
  field: SortField
  order: 'asc' | 'desc'
}

export interface SearchState {
  filters: FlightFilters
  sort: Sort
  page: number
  flight?: number
}

export const MAX_WINDOW_DAYS = 7
export const DEFAULT_SORT: Sort = { field: 'date', order: 'asc' }

// Record<SortField, ...> makes the compiler check that no sort field of the API is missing.
const SORT_FIELDS: Record<SortField, true> = {
  carrier: true,
  flight_no: true,
  dep: true,
  arr: true,
  date: true,
  aircraft: true,
  seats: true,
  male: true,
  female: true,
  child: true,
  infant: true,
  total: true,
  load_factor: true,
}

function isDate(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false
  const date = new Date(`${value}T00:00:00Z`)
  // 2023-02-30 would roll over to 2 March. Year 0 exists in JavaScript but not in the API.
  return (
    !Number.isNaN(date.getTime()) && date.toISOString().startsWith(value) && value >= '0001-01-01'
  )
}

/**
 * URL -> state. People edit and cut links, so a value the API would reject is dropped
 * instead of turning the whole page into an error.
 */
export function parseSearch(search: URLSearchParams): SearchState {
  const text = (name: string, pattern: RegExp) => {
    const value = search.get(name)?.trim().toUpperCase()
    return value && pattern.test(value) ? value : undefined
  }
  const number = (name: string, max: number, pattern: RegExp) => {
    const value = text(name, pattern)
    return value !== undefined && Number(value) <= max ? Number(value) : undefined
  }
  const range = (name: string, max: number, pattern: RegExp) => {
    const low = number(`min_${name}`, max, pattern)
    const high = number(`max_${name}`, max, pattern)
    return low !== undefined && high !== undefined && low > high ? [] : [low, high]
  }

  const dateText = search.get('date') ?? ''
  const date = isDate(dateText) ? dateText : undefined
  const [min_total, max_total] = range('total', 1000, /^\d{1,4}$/)
  const [min_lf, max_lf] = range('lf', 1, /^(\d|\d?\.\d+)$/)
  const filters: FlightFilters = {
    date,
    // A window without a date has no meaning, the API rejects it.
    window_days: (date && number('window_days', MAX_WINDOW_DAYS, /^\d$/)) || undefined,
    carrier: text('carrier', /^[A-Z0-9]{2,3}$/),
    flight_no: text('flight_no', /^\d{1,4}$/),
    dep: text('dep', /^[A-Z]{3}$/),
    arr: text('arr', /^[A-Z]{3}$/),
    aircraft: text('aircraft', /^[A-Z0-9]{3,4}$/),
    min_total,
    max_total,
    min_lf,
    max_lf,
  }

  const field = search.get('sort') ?? ''
  return {
    filters,
    sort: {
      field: Object.hasOwn(SORT_FIELDS, field) ? (field as SortField) : DEFAULT_SORT.field,
      order: search.get('order') === 'desc' ? 'desc' : 'asc',
    },
    page: number('page', 1_000_000, /^\d{1,7}$/) || 1,
    flight: number('flight', Number.MAX_SAFE_INTEGER, /^\d{1,16}$/) || undefined,
  }
}

/** State -> URL. Defaults are left out to keep links short. */
export function toSearch({ filters, sort, page, flight }: SearchState): URLSearchParams {
  const search = new URLSearchParams()
  for (const [name, value] of Object.entries(filters)) {
    if (value === undefined || value === null) continue
    if (name === 'window_days' && (!filters.date || value === 0)) continue
    search.set(name, String(value))
  }
  if (sort.field !== DEFAULT_SORT.field) search.set('sort', sort.field)
  if (sort.order !== DEFAULT_SORT.order) search.set('order', sort.order)
  if (page > 1) search.set('page', String(page))
  if (flight) search.set('flight', String(flight))
  return search
}
