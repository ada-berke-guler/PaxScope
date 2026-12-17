import type { FlightFilters, Meta } from '../api/client'
import { addDays, formatDate } from './format'
import { MAX_WINDOW_DAYS } from './searchState'

export interface NoResultsHelp {
  reason: string
  /** A wider date window could find flights */
  canWidenDates: boolean
}

/** The most likely reason why a search has no results. */
export function explainNoResults(
  filters: FlightFilters,
  range: Meta['date_range'] | undefined,
): NoResultsHelp {
  const { date, dep, arr } = filters
  const days = filters.window_days ?? 0

  if (dep && dep === arr) {
    return { reason: 'Departure and arrival are the same airport.', canWidenDates: false }
  }
  if (date && range?.min && range.max) {
    const { min, max } = range
    // ISO dates sort like text.
    if (addDays(date, days) < min || addDays(date, -days) > max) {
      return {
        reason: `There are only flights from ${formatDate(min)} to ${formatDate(max)}.`,
        canWidenDates: false,
      }
    }
  }
  if (date && days < MAX_WINDOW_DAYS) {
    return {
      reason: 'There may be a matching flight a few days earlier or later.',
      canWidenDates: true,
    }
  }
  return {
    reason: 'No flight matches all filters together. Remove one or widen a range.',
    canWidenDates: false,
  }
}
