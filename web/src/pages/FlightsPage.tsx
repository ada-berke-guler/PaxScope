import {
  Alert,
  Button,
  Group,
  Pagination,
  Paper,
  Stack,
  Text,
  Title,
  VisuallyHidden,
} from '@mantine/core'
import { IconAlertTriangle, IconDownload } from '@tabler/icons-react'
import { useEffect, useMemo } from 'react'
import { FlightFilters } from '../components/FlightFilters'
import { FlightTable } from '../components/FlightTable'
import { LoadFactorLegend } from '../components/LoadFactorLegend'
import { NoResults } from '../components/NoResults'
import { SimilarFlightsDrawer } from '../components/SimilarFlightsDrawer'
import { SummaryCards } from '../components/SummaryCards'
import { useFilters } from '../hooks/useFilters'
import { useFlights } from '../hooks/useFlights'
import { useFlightSummary } from '../hooks/useFlightSummary'
import { useMeta } from '../hooks/useMeta'
import { useThresholds } from '../hooks/useThresholds'
import { csvExportUrl } from '../utils/csvExport'
import { formatNumber } from '../utils/format'
import { focusResults, RESULTS_ID } from '../utils/results'
import classes from './FlightsPage.module.css'

const PAGE_SIZE = 50

export function FlightsPage() {
  const { filters, sort, page, flight, isDefault, setFilters, setSort, setPage, setFlight, reset } =
    useFilters()
  const [thresholds, setThresholds] = useThresholds()
  const { data: meta } = useMeta()
  const aircraftNames = useMemo(
    () => new Map(meta?.aircraft.map((a) => [a.type_code, a.name])),
    [meta],
  )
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

  // Empty while loading: a screen reader only reads a text that changes.
  const announcement =
    !data || isPlaceholderData || pageTooHigh || flights.error
      ? ''
      : data.total === 0
        ? 'No flights found'
        : `${formatNumber(data.total)} ${data.total === 1 ? 'flight' : 'flights'} found, page ${page} of ${pageCount}`

  return (
    <div className={classes.page}>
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
      <VisuallyHidden role="status">{announcement}</VisuallyHidden>
      <section id={RESULTS_ID} tabIndex={-1} aria-label="Results" className={classes.results}>
        <div className={classes.toolbar}>
          <Title order={2} size="h4">
            Flights
          </Title>
          {!flights.error && (
            <div className={classes.legend}>
              <LoadFactorLegend thresholds={thresholds} onChange={setThresholds} />
            </div>
          )}
          {!flights.error && data?.total !== 0 && (
            <Text size="sm" c="dimmed" className={classes.hint}>
              Select a flight number to compare it.
            </Text>
          )}
          {/* A plain link: the browser streams the file to disk, however large it is. */}
          {data && data.total > 0 && !flights.error && (
            <Button
              component="a"
              href={csvExportUrl(filters, sort)}
              variant="default"
              size="xs"
              className={classes.export}
              leftSection={<IconDownload size={14} />}
            >
              Export CSV
            </Button>
          )}
        </div>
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
            <Paper withBorder radius="md" className={classes.table}>
              {data?.total === 0 ? (
                <NoResults
                  filters={filters}
                  dateRange={meta?.date_range}
                  // The buttons disappear with the message, so the focus needs a new place.
                  onChange={(changes) => {
                    setFilters(changes)
                    focusResults()
                  }}
                  onReset={() => {
                    reset()
                    focusResults()
                  }}
                />
              ) : (
                <FlightTable
                  flights={pageTooHigh ? undefined : data?.items}
                  isUpdating={isPlaceholderData}
                  sort={sort}
                  onSortChange={setSort}
                  thresholds={thresholds}
                  aircraftNames={aircraftNames}
                  onSelect={setFlight}
                />
              )}
            </Paper>
            {data && data.total > 0 && !pageTooHigh && (
              <Group justify="space-between">
                <Text size="sm" c="dimmed">
                  {formatNumber((page - 1) * PAGE_SIZE + 1)}–
                  {formatNumber(Math.min(page * PAGE_SIZE, data.total))} of{' '}
                  {formatNumber(data.total)} flights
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
      </section>
      <SimilarFlightsDrawer
        flightId={flight}
        onClose={() => setFlight(undefined)}
        thresholds={thresholds}
        aircraftNames={aircraftNames}
      />
    </div>
  )
}
