import createClient from 'openapi-fetch'
import type { components, paths } from './schema'

export type Flight = components['schemas']['Flight']
export type FlightPage = components['schemas']['FlightPage']
export type FlightSummary = components['schemas']['FlightSummary']
export type Meta = components['schemas']['Meta']
export type FlightListParams = NonNullable<paths['/flights']['get']['parameters']['query']>
/** Filters shared by the table and the summary */
export type FlightFilters = NonNullable<paths['/flights/summary']['get']['parameters']['query']>
export type SimilarFlights = components['schemas']['SimilarFlights']
export type SimilarBy = NonNullable<
  NonNullable<paths['/flights/{flight_id}/similar']['get']['parameters']['query']>['by']
>
export type SortField = NonNullable<FlightListParams['sort']>

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'

export const api = createClient<paths>({ baseUrl: API_BASE_URL })

/** openapi-fetch returns errors instead of throwing them. TanStack Query needs them thrown. */
export async function unwrap<T>(
  request: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, response } = await request
  if (!response.ok || data === undefined) {
    throw new Error(`The API answered with status ${response.status}`)
  }
  return data
}
