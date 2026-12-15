import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { api, unwrap, type FlightListParams } from '../api/client'

export function useFlights(params: FlightListParams) {
  return useQuery({
    // Every parameter is part of the key, so each page and sort order is cached separately.
    queryKey: ['flights', params],
    queryFn: ({ signal }) => unwrap(api.GET('/flights', { params: { query: params }, signal })),
    // Keep showing the old page while the next one loads, instead of an empty table.
    placeholderData: keepPreviousData,
  })
}
