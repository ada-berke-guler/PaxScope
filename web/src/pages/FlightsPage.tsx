import { Alert, Button, Group, Pagination, Paper, Stack, Text } from '@mantine/core'
import { IconAlertTriangle } from '@tabler/icons-react'
import { useState } from 'react'
import { FlightTable, type Sort } from '../components/FlightTable'
import { useFlights } from '../hooks/useFlights'
import { formatNumber } from '../utils/format'

const PAGE_SIZE = 50

export function FlightsPage() {
  const [page, setPage] = useState(1)
  const [sort, setSort] = useState<Sort>({ field: 'date', order: 'asc' })
  const { data, error, isFetching, isPlaceholderData, refetch } = useFlights({
    sort: sort.field,
    order: sort.order,
    page,
    page_size: PAGE_SIZE,
  })

  const changeSort = (next: Sort) => {
    setSort(next)
    setPage(1) // page 7 of the old order means nothing in the new one
  }

  if (error) {
    return (
      <Alert color="red" icon={<IconAlertTriangle />} title="Could not load the flights">
        <Stack align="flex-start" gap="sm">
          <Text size="sm">
            {error.message}. The server may be starting up, try again in a moment.
          </Text>
          <Button
            size="xs"
            color="red"
            variant="outline"
            loading={isFetching}
            onClick={() => refetch()}
          >
            Try again
          </Button>
        </Stack>
      </Alert>
    )
  }

  const first = (page - 1) * PAGE_SIZE + 1
  const last = data ? Math.min(page * PAGE_SIZE, data.total) : 0

  return (
    <Stack>
      <Paper withBorder radius="md">
        <FlightTable
          flights={data?.items}
          isUpdating={isPlaceholderData}
          sort={sort}
          onSortChange={changeSort}
        />
      </Paper>
      {data && data.total > 0 && (
        <Group justify="space-between">
          <Text size="sm" c="dimmed">
            {formatNumber(first)}–{formatNumber(last)} of {formatNumber(data.total)} flights
          </Text>
          <Pagination
            value={page}
            onChange={setPage}
            total={Math.ceil(data.total / PAGE_SIZE)}
            size="sm"
            getControlProps={(control) => ({ 'aria-label': `${control} page` })}
          />
        </Group>
      )}
    </Stack>
  )
}
