import { createTheme, MantineProvider, RangeSlider, type CSSVariablesResolver } from '@mantine/core'
import { QueryClientProvider, type QueryClient } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { BrowserRouter } from 'react-router'
import sliderClasses from './Slider.module.css'

const FONT =
  "'Hanken Grotesk Variable', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"

const theme = createTheme({
  fontFamily: FONT,
  headings: { fontFamily: FONT },
  colors: {
    // The grays of dark mode with a hint of the petrol of the header. 7 is panels, 8 the page.
    dark: [
      '#d3dadc',
      '#b9c3c6',
      '#94a1a5',
      '#6b7a80',
      '#3d4d53',
      '#324147',
      '#273439',
      '#1f2b30',
      '#162024',
      '#0f171a',
    ],
  },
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
  dark: { '--mantine-color-dimmed': '#a5b1b5', '--mantine-color-placeholder': '#9aa7ab' },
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
