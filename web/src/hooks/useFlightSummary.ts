import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { api, unwrap, type FlightFilters } from '../api/client'

/** Only the filters are in the key: sorting or paging does not reload the summary. */
export function useFlightSummary(filters: FlightFilters) {
  return useQuery({
    queryKey: ['flight-summary', filters],
    queryFn: ({ signal }) =>
      unwrap(api.GET('/flights/summary', { params: { query: filters }, signal })),
    placeholderData: keepPreviousData,
  })
}
