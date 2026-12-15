import { QueryClient } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { AppProviders } from '../AppProviders'

/** For render(..., { wrapper: createWrapper() }). Every test gets its own empty cache. */
export function createWrapper() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return ({ children }: { children: ReactNode }) => (
    <AppProviders queryClient={queryClient}>{children}</AppProviders>
  )
}
