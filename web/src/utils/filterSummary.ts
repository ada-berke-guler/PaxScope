import type { FlightFilters } from '../api/client'
import { formatDate } from './format'

function range(
  low: number | null | undefined,
  high: number | null | undefined,
  format: (value: number) => string,
): string | undefined {
  if (low != null && high != null) return `${format(low)} to ${format(high)}`
  if (low != null) return `${format(low)} or more`
  if (high != null) return `up to ${format(high)}`
}

/** The active filters as short texts, for when the filter panel is closed on a phone. */
export function filterSummary(filters: FlightFilters): string[] {
  const { date, window_days, carrier, flight_no, dep, arr, aircraft } = filters
  const total = range(filters.min_total, filters.max_total, String)
  const loadFactor = range(filters.min_lf, filters.max_lf, (ratio) => `${Math.round(ratio * 100)}%`)
  return [
    date && formatDate(date) + (window_days ? ` ± ${window_days} days` : ''),
    carrier && `carrier ${carrier}`,
    flight_no && `flight ${flight_no}`,
    dep && `from ${dep}`,
    arr && `to ${arr}`,
    aircraft && `aircraft ${aircraft}`,
    total && `passengers ${total}`,
    loadFactor && `load factor ${loadFactor}`,
  ].filter((text): text is string => Boolean(text))
}
