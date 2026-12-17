import { Alert, Button, Group, Pagination, Paper, Stack, Text } from '@mantine/core'
import { IconAlertTriangle, IconDownload } from '@tabler/icons-react'
import { useEffect } from 'react'
import { FlightFilters } from '../components/FlightFilters'
import { FlightTable } from '../components/FlightTable'
import { LoadFactorLegend } from '../components/LoadFactorLegend'
import { SimilarFlightsDrawer } from '../components/SimilarFlightsDrawer'
import { SummaryCards } from '../components/SummaryCards'
import { useFilters } from '../hooks/useFilters'
import { useFlights } from '../hooks/useFlights'
import { useFlightSummary } from '../hooks/useFlightSummary'
import { useMeta } from '../hooks/useMeta'
import { useThresholds } from '../hooks/useThresholds'
import { csvExportUrl } from '../utils/csvExport'
import { formatNumber } from '../utils/format'

const PAGE_SIZE = 50

export function FlightsPage() {
  const { filters, sort, page, flight, isDefault, setFilters, setSort, setPage, setFlight, reset } =
    useFilters()
  const [thresholds, setThresholds] = useThresholds()
  const { data: meta } = useMeta()
  const summary = useFlightSummary(filters)
  const flights = useFlights({
    ...filters,
    sort: sort.field,
    order: sort.order,
    page,
    page_size: PAGE_SIZE,
  })
  const { data, isPlaceholderData } = flights

  const pageCount = data ? Math.ceil(data.total / PAGE_SIZE) : 0
  // An old link can point past the last page. "replace" keeps the bad page out of the history.
  const pageTooHigh = !isPlaceholderData && pageCount > 0 && page > pageCount
  useEffect(() => {
    if (pageTooHigh) setPage(pageCount, { replace: true })
  })

  return (
    <Stack>
      <FlightFilters
        meta={meta}
        filters={filters}
        onChange={setFilters}
        canReset={!isDefault}
        onReset={reset}
      />
      <SummaryCards
        summary={summary.data}
        isUpdating={summary.isPlaceholderData}
        hasError={summary.isError}
      />
      {flights.error ? (
        <Alert color="red" icon={<IconAlertTriangle />} title="Could not load the flights">
          <Stack align="flex-start" gap="sm">
            <Text size="sm">
              {flights.error.message}. The server may be starting up, try again in a moment.
            </Text>
            <Button
              size="xs"
              color="red"
              variant="outline"
              loading={flights.isFetching}
              onClick={() => {
                void flights.refetch()
                if (summary.isError) void summary.refetch()
              }}
            >
              Try again
            </Button>
          </Stack>
        </Alert>
      ) : (
        <>
          <Group justify="space-between">
            <LoadFactorLegend thresholds={thresholds} onChange={setThresholds} />
            {/* A plain link: the browser streams the file to disk, however large it is. */}
            {data && data.total > 0 && (
              <Button
                component="a"
                href={csvExportUrl(filters, sort)}
                variant="default"
                size="xs"
                leftSection={<IconDownload size={14} />}
              >
                Export CSV
              </Button>
            )}
          </Group>
          <Text size="sm" c="dimmed">
            Select a flight number to compare the flight with similar ones.
          </Text>
          <Paper withBorder radius="md">
            <FlightTable
              flights={pageTooHigh ? undefined : data?.items}
              isUpdating={isPlaceholderData}
              sort={sort}
              onSortChange={setSort}
              thresholds={thresholds}
              onSelect={setFlight}
            />
          </Paper>
          {data && data.total > 0 && !pageTooHigh && (
            <Group justify="space-between">
              <Text size="sm" c="dimmed">
                {formatNumber((page - 1) * PAGE_SIZE + 1)}–
                {formatNumber(Math.min(page * PAGE_SIZE, data.total))} of {formatNumber(data.total)}{' '}
                flights
              </Text>
              <Pagination
                value={page}
                onChange={setPage}
                total={pageCount}
                size="sm"
                // White on the bright cyan of dark mode is hard to read.
                style={{ '--pagination-active-color': 'light-dark(white, black)' }}
                getControlProps={(control) => ({ 'aria-label': `${control} page` })}
              />
            </Group>
          )}
        </>
      )}
      <SimilarFlightsDrawer
        flightId={flight}
        onClose={() => setFlight(undefined)}
        thresholds={thresholds}
      />
    </Stack>
  )
}
