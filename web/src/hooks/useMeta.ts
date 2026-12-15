import { useQuery } from '@tanstack/react-query'
import { api, unwrap } from '../api/client'

export function useMeta() {
  return useQuery({
    queryKey: ['meta'],
    queryFn: ({ signal }) => unwrap(api.GET('/meta', { signal })),
    staleTime: Infinity, // only changes when the data is reloaded
  })
}
