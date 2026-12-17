import { Button, Group, Stack, Text } from '@mantine/core'
import { IconCalendarPlus, IconFilterOff } from '@tabler/icons-react'
import type { FlightFilters, Meta } from '../api/client'
import { filterSummary } from '../utils/filterSummary'
import { explainNoResults } from '../utils/noResults'
import { MAX_WINDOW_DAYS } from '../utils/searchState'

interface Props {
  filters: FlightFilters
  dateRange: Meta['date_range'] | undefined
  onChange: (changes: Partial<FlightFilters>) => void
  onReset: () => void
}

/** Takes the place of the table: says why it is empty and offers a way out. */
export function NoResults({ filters, dateRange, onChange, onReset }: Props) {
  const active = filterSummary(filters)
  const { reason, canWidenDates } = explainNoResults(filters, dateRange)

  return (
    <Stack align="center" gap="xs" px="md" py="xl" ta="center">
      <Text fw={600}>No flights found</Text>
      {active.length > 0 && (
        <>
          <Text size="sm">{reason}</Text>
          <Text size="sm" c="dimmed">
            Your search: {active.join(', ')}
          </Text>
          <Group justify="center" mt="xs">
            {canWidenDates && (
              <Button
                // White on the bright cyan of dark mode is hard to read.
                style={{ '--button-color': 'light-dark(white, black)' }}
                leftSection={<IconCalendarPlus size={16} />}
                onClick={() => onChange({ window_days: MAX_WINDOW_DAYS })}
              >
                Search ± {MAX_WINDOW_DAYS} days
              </Button>
            )}
            <Button variant="default" leftSection={<IconFilterOff size={16} />} onClick={onReset}>
              Reset filters
            </Button>
          </Group>
        </>
      )}
    </Stack>
  )
}
