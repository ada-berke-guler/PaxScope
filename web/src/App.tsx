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
    <div className={classes.app}>
      <SkipLink />
      <header className={classes.header}>
        <Container size="xl">
          <Group justify="space-between">
            <Group gap="sm" wrap="nowrap">
              <Mark />
              <div className={classes.name}>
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
      <Container size="xl" component="main" className={classes.main}>
        <FlightsPage />
      </Container>
    </div>
  )
}

/** The favicon, so the tab and the page show the same sign. */
function Mark() {
  return (
    <svg className={classes.mark} viewBox="0 0 32 32" aria-hidden>
      <rect width="32" height="32" rx="7" className={classes.markTile} />
      <g className={classes.markShapes}>
        <rect x="6" y="23" width="4" height="4" rx="1" />
        <rect x="14" y="20.5" width="4" height="6.5" rx="1" />
        <rect x="22" y="18" width="4" height="9" rx="1" />
        {/* The plane climbs in the direction of the columns and stays clear of them. */}
        <path
          transform="translate(13.5 10.5) rotate(-40) scale(0.7) translate(-12 -12)"
          d="M16 10h4a2 2 0 0 1 0 4h-4l-4 7h-3l2 -7h-4l-2 2h-3l2 -4l-2 -4h3l2 2h4l-2 -7h3z"
        />
      </g>
    </svg>
  )
}
