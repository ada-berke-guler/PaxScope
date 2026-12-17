import {
  Alert,
  Button,
  Drawer,
  Group,
  NumberInput,
  Paper,
  SegmentedControl,
  SimpleGrid,
  Skeleton,
  Stack,
  Table,
  Text,
} from '@mantine/core'
import { IconAlertTriangle } from '@tabler/icons-react'
import { useState, type ReactNode } from 'react'
import type { SimilarBy, SimilarFlights } from '../api/client'
import { useSimilarFlights } from '../hooks/useSimilarFlights'
import { formatDate, formatNumber, formatPercent, formatSigned } from '../utils/format'
import { loadFactorLevel, type Thresholds } from '../utils/loadFactor'
import { MAX_WINDOW_DAYS } from '../utils/searchState'
import { Distribution, DistributionKey } from './Distribution'
import tableClasses from './FlightTable.module.css'
import loadFactorClasses from './LoadFactor.module.css'
import { LoadFactorMark } from './LoadFactorMark'

interface Props {
  /** undefined = closed */
  flightId: number | undefined
  onClose: () => void
  thresholds: Thresholds
  /** Type code -> full name, empty while loading */
  aircraftNames: ReadonlyMap<string, string>
}

const CRITERIA: { value: SimilarBy; label: string }[] = [
  { value: 'route', label: 'Route' },
  { value: 'flight_no', label: 'Flight number' },
  { value: 'weekday', label: 'Weekday' },
]
const CRITERIA_HELP: Record<SimilarBy, string> = {
  route: 'All flights with the same departure and arrival.',
  flight_no: 'The same carrier and flight number on other days.',
  weekday: 'The same route on the same day of the week.',
}

/** Flights like the selected one, and how far it is from their average (A4). */
export function SimilarFlightsDrawer({ flightId, onClose, thresholds, aircraftNames }: Props) {
  const [by, setBy] = useState<SimilarBy>('route')
  const [windowDays, setWindowDays] = useState(MAX_WINDOW_DAYS)

  // The drawer slides out after flightId is gone. Keep its content until then.
  const [shownId, setShownId] = useState(flightId)
  if (flightId !== undefined && flightId !== shownId) setShownId(flightId)

  const similar = useSimilarFlights(shownId, by, windowDays)
  const { data } = similar

  return (
    <Drawer
      opened={flightId !== undefined}
      onClose={onClose}
      position="right"
      size="lg"
      title={<Text fw={600}>Similar flights</Text>}
      closeButtonProps={{ 'aria-label': 'Close similar flights' }}
    >
      <Stack>
        {data && (
          <div>
            <Text fw={600} size="lg">
              {data.flight.carrier} {data.flight.flight_no}, {data.flight.dep} to {data.flight.arr}
            </Text>
            <Text size="sm" c="dimmed">
              {formatDate(data.flight.date)}, {data.flight.carrier_name},{' '}
              {aircraftNames.get(data.flight.aircraft) ?? data.flight.aircraft} with{' '}
              {data.flight.seats} seats
            </Text>
            {/* The table shows these columns on wider screens. */}
            <Text size="sm" c="dimmed" hiddenFrom="sm">
              {data.flight.male} male, {data.flight.female} female, {data.flight.child} child,{' '}
              {data.flight.infant} infant
            </Text>
          </div>
        )}
        <div>
          <SegmentedControl
            fullWidth
            aria-label="Similar by"
            data={CRITERIA}
            value={by}
            onChange={(value) => setBy(value as SimilarBy)}
          />
          <Text size="xs" c="dimmed" mt={4}>
            {CRITERIA_HELP[by]}
          </Text>
        </div>
        <NumberInput
          label="± days"
          description={data && `${formatDate(data.date_from)} to ${formatDate(data.date_to)}`}
          inputWrapperOrder={['label', 'input', 'description']}
          min={0}
          max={MAX_WINDOW_DAYS}
          clampBehavior="strict"
          allowDecimal={false}
          allowNegative={false}
          value={windowDays}
          onChange={(value) => setWindowDays(Number(value))}
        />
        {similar.isError ? (
          <Alert
            color="red"
            icon={<IconAlertTriangle />}
            title="Could not load the similar flights"
          >
            <Stack align="flex-start" gap="sm">
              <Text size="sm">
                {similar.error.message}. The flight may not exist, or the server may be starting up.
              </Text>
              <Button
                size="xs"
                color="red"
                variant="outline"
                loading={similar.isFetching}
                onClick={() => void similar.refetch()}
              >
                Try again
              </Button>
            </Stack>
          </Alert>
        ) : data ? (
          <div
            className={similar.isPlaceholderData ? tableClasses.updating : undefined}
            aria-busy={similar.isPlaceholderData}
          >
            <Comparison data={data} thresholds={thresholds} aircraftNames={aircraftNames} />
          </div>
        ) : (
          <Skeleton height={240} />
        )}
      </Stack>
    </Drawer>
  )
}

/** Rounded like the table, so equal percentages on screen also count as equal. */
const toPercent = (ratio: number) => Math.round(ratio * 1000) / 10

function Comparison({
  data,
  thresholds,
  aircraftNames,
}: { data: SimilarFlights } & Pick<Props, 'thresholds' | 'aircraftNames'>) {
  const { flight, group, deviation, items } = data
  // The group has an average exactly when it has flights.
  if (!deviation || group.avg_passengers === null || group.load_factor === null) {
    return (
      <Text c="dimmed" ta="center" py="xl">
        No similar flights in this period
      </Text>
    )
  }

  return (
    <Stack>
      <SimpleGrid cols={{ base: 1, xs: 2 }}>
        <Deviation
          label="Passengers"
          value={String(flight.total)}
          difference={formatSigned(deviation.total)}
          average={group.avg_passengers.toFixed(1)}
        >
          <Distribution
            values={items.map((item) => item.total)}
            current={flight.total}
            aboveAverage={deviation.total > 0}
          />
        </Deviation>
        <Deviation
          label="Load factor"
          value={formatPercent(flight.load_factor)}
          // A difference between two percentages is in points: 80% to 84% is +4 points, not +4%.
          difference={`${formatSigned(deviation.load_factor * 100)} points`}
          average={formatPercent(group.load_factor)}
        >
          <Distribution
            values={items.map((item) => toPercent(item.load_factor))}
            current={toPercent(flight.load_factor)}
            aboveAverage={deviation.load_factor > 0}
            unit="%"
          />
        </Deviation>
      </SimpleGrid>
      <DistributionKey />
      <Text size="sm" c="dimmed">
        {formatNumber(group.total_flights)} similar{' '}
        {group.total_flights === 1 ? 'flight' : 'flights'}
      </Text>
      <Table className={tableClasses.table} verticalSpacing={6} horizontalSpacing="xs">
        <Table.Thead>
          <Table.Tr>
            <Table.Th>Date</Table.Th>
            <Table.Th>Flight</Table.Th>
            <Table.Th visibleFrom="xs">Aircraft</Table.Th>
            <Table.Th ta="right">Total</Table.Th>
            <Table.Th ta="right">Load factor</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {items.map((item) => {
            const level = loadFactorLevel(item.load_factor, thresholds)
            return (
              <Table.Tr key={item.id}>
                <Table.Td>{formatDate(item.date)}</Table.Td>
                <Table.Td>
                  {item.carrier} {item.flight_no}
                </Table.Td>
                <Table.Td visibleFrom="xs" title={aircraftNames.get(item.aircraft)}>
                  {item.aircraft}
                </Table.Td>
                <Table.Td ta="right">{item.total}</Table.Td>
                <Table.Td ta="right" className={loadFactorClasses.cell} data-level={level}>
                  <span className={tableClasses.loadFactor}>
                    <LoadFactorMark level={level} />
                    {formatPercent(item.load_factor)}
                  </span>
                </Table.Td>
              </Table.Tr>
            )
          })}
        </Table.Tbody>
      </Table>
    </Stack>
  )
}

interface DeviationProps {
  label: string
  value: string
  difference: string
  average: string
  children: ReactNode
}

function Deviation({ label, value, difference, average, children }: DeviationProps) {
  return (
    <Paper withBorder radius="md" p="sm" role="group" aria-label={label}>
      <Text size="sm" c="dimmed">
        {label}
      </Text>
      <Group gap="xs" align="baseline">
        <Text fz={24} fw={600} lh={1.3}>
          {value}
        </Text>
        <Text size="sm" fw={600}>
          {difference}
        </Text>
      </Group>
      <Text size="xs" c="dimmed">
        average of similar flights: {average}
      </Text>
      {children}
    </Paper>
  )
}
