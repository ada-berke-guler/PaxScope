import { createTheme, MantineProvider } from '@mantine/core'
import { QueryClientProvider, type QueryClient } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { BrowserRouter } from 'react-router'

const theme = createTheme({ primaryColor: 'cyan', primaryShade: { light: 8, dark: 6 } })

interface Props {
  queryClient: QueryClient
  children: ReactNode
}

/** Everything the app needs around it. The tests use it too, so they run with the same settings. */
export function AppProviders({ queryClient, children }: Props) {
  return (
    <MantineProvider theme={theme} defaultColorScheme="auto">
      <QueryClientProvider client={queryClient}>
        {/* The URL is the state of the filters, so the page must follow it at once. With React
            transitions it lagged behind, and a quick second filter change undid the first. */}
        <BrowserRouter useTransitions={false}>{children}</BrowserRouter>
      </QueryClientProvider>
    </MantineProvider>
  )
}
