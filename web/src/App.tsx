import { Badge, Container, Group, Text, Title, Tooltip } from '@mantine/core'
import classes from './App.module.css'
import { SkipLink } from './components/SkipLink'
import { useMeta } from './hooks/useMeta'
import { FlightsPage } from './pages/FlightsPage'
import { formatDate } from './utils/format'

const withoutWeekday = (iso: string) => formatDate(iso).split(', ')[1]

export function App() {
  const { data: meta } = useMeta()
  const { min, max } = meta?.date_range ?? {}

  return (
    <>
      <SkipLink />
      <header className={classes.header}>
        <Container size="xl">
          <Group justify="space-between">
            <Group gap="sm" wrap="nowrap">
              <Mark />
              <div>
                <Title order={1} size="h2" lh={1.2}>
                  PaxScope
                </Title>
                <Text size="sm" className={classes.tagline}>
                  Passenger figures and load factor per flight
                  {min && max && `, ${withoutWeekday(min)} to ${withoutWeekday(max)}`}
                </Text>
              </div>
            </Group>
            {/* Shown even when /meta fails: simulated data must never look real. */}
            {(meta?.is_synthetic ?? true) && (
              <Tooltip
                label={meta?.notice}
                disabled={!meta}
                multiline
                w={300}
                events={{ hover: true, focus: true, touch: true }}
              >
                <Badge className={classes.simulated} size="lg" tt="none" tabIndex={0}>
                  Simulated flight-level data
                </Badge>
              </Tooltip>
            )}
          </Group>
        </Container>
      </header>
      <Container size="xl" py="lg" component="main">
        <FlightsPage />
      </Container>
    </>
  )
}

/** The favicon, so the tab and the page show the same sign. */
function Mark() {
  return (
    <svg className={classes.mark} viewBox="0 0 32 32" width={40} height={40} aria-hidden>
      <rect width="32" height="32" rx="7" className={classes.markTile} />
      <g className={classes.markBars}>
        <rect x="7" y="17" width="4" height="8" rx="1" />
        <rect x="14" y="12" width="4" height="13" rx="1" />
        <rect x="21" y="7" width="4" height="18" rx="1" />
      </g>
    </svg>
  )
}
