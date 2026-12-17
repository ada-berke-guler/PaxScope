import { Badge, Container, Group, Stack, Text, Title, Tooltip } from '@mantine/core'
import { SkipLink } from './components/SkipLink'
import { useMeta } from './hooks/useMeta'
import { FlightsPage } from './pages/FlightsPage'
import { formatDate } from './utils/format'

export function App() {
  const { data: meta } = useMeta()
  const { min, max } = meta?.date_range ?? {}

  return (
    <Container size="xl" py="lg">
      <SkipLink />
      <Stack>
        <Group justify="space-between" align="flex-end" component="header">
          <div>
            <Title order={1} size="h2">
              PaxScope
            </Title>
            <Text c="dimmed" size="sm">
              Passenger figures and load factor per flight
              {min && max && `, ${formatDate(min)} to ${formatDate(max)}`}
            </Text>
          </div>
          {/* Shown even when /meta fails: simulated data must never look real. */}
          {(meta?.is_synthetic ?? true) && (
            <Tooltip
              label={meta?.notice}
              disabled={!meta}
              multiline
              w={300}
              events={{ hover: true, focus: true, touch: true }}
            >
              <Badge
                variant="light"
                color="orange"
                c="light-dark(#9c3206, var(--mantine-color-orange-0))"
                size="lg"
                tt="none"
                tabIndex={0}
              >
                Simulated flight-level data
              </Badge>
            </Tooltip>
          )}
        </Group>
        <main>
          <FlightsPage />
        </main>
      </Stack>
    </Container>
  )
}
