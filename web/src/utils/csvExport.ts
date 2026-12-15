import { API_BASE_URL, type FlightFilters } from '../api/client'
import { toSearch, type Sort } from './searchState'

/** Address of the CSV file with every flight that matches, in the order of the table (U6). */
export function csvExportUrl(filters: FlightFilters, sort: Sort): string {
  // The URL of the page already uses the parameter names of the API.
  const search = toSearch({ filters, sort, page: 1 })
  return `${API_BASE_URL}/flights/export.csv${search.size ? `?${search}` : ''}`
}
