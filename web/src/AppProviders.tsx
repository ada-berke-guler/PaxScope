import { createTheme, MantineProvider, RangeSlider, type CSSVariablesResolver } from '@mantine/core'
import { QueryClientProvider, type QueryClient } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { BrowserRouter } from 'react-router'
import sliderClasses from './Slider.module.css'

const theme = createTheme({
  primaryColor: 'cyan',
  primaryShade: { light: 9, dark: 6 },
  components: {
    RangeSlider: RangeSlider.extend({
      defaultProps: { thumbSize: 18 },
      classNames: { thumb: sliderClasses.thumb },
    }),
  },
})

/** The default muted and placeholder colors of Mantine are below the 4.5:1 contrast of WCAG AA. */
const cssVariablesResolver: CSSVariablesResolver = () => ({
  variables: {},
  light: { '--mantine-color-dimmed': '#5c656e', '--mantine-color-placeholder': '#6c757d' },
  dark: { '--mantine-color-dimmed': '#a6a6a6', '--mantine-color-placeholder': '#999999' },
})

interface Props {
  queryClient: QueryClient
  children: ReactNode
}

/** Everything the app needs around it. The tests use it too, so they run with the same settings. */
export function AppProviders({ queryClient, children }: Props) {
  return (
    <MantineProvider
      theme={theme}
      cssVariablesResolver={cssVariablesResolver}
      defaultColorScheme="auto"
    >
      <QueryClientProvider client={queryClient}>
        {/* The URL is the state of the filters, so the page must follow it at once. With React
            transitions it lagged behind, and a quick second filter change undid the first. */}
        <BrowserRouter useTransitions={false}>{children}</BrowserRouter>
      </QueryClientProvider>
    </MantineProvider>
  )
}
