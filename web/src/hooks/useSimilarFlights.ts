import { skipToken, useQuery } from '@tanstack/react-query'
import { api, unwrap, type SimilarBy } from '../api/client'

/** Does not load anything while `flightId` is undefined. */
export function useSimilarFlights(flightId: number | undefined, by: SimilarBy, windowDays: number) {
  return useQuery({
    queryKey: ['similar-flights', flightId, by, windowDays],
    queryFn:
      flightId === undefined
        ? skipToken
        : ({ signal }) =>
            unwrap(
              api.GET('/flights/{flight_id}/similar', {
                params: {
                  path: { flight_id: flightId },
                  query: { by, window_days: windowDays },
                },
                signal,
              }),
            ),
    // Another criterion: keep the old list until the new one is here. Another flight: never show
    // the numbers of the previous one.
    placeholderData: (previous) => (previous?.flight.id === flightId ? previous : undefined),
  })
}
