import { Paper, Skeleton, Text } from '@mantine/core'
import type { FlightSummary } from '../api/client'
import { formatNumber, formatPercent } from '../utils/format'
import classes from './SummaryCards.module.css'

interface Props {
  /** undefined while loading */
  summary: FlightSummary | undefined
  isUpdating: boolean
  hasError: boolean
}

const percent = (ratio: number | null) => (ratio === null ? '–' : formatPercent(ratio))

const CARDS: { label: string; note: string; value: (s: FlightSummary) => string }[] = [
  { label: 'Flights', note: 'matching the filters', value: (s) => formatNumber(s.total_flights) },
  {
    label: 'Passengers',
    note: 'including infants',
    value: (s) => formatNumber(s.total_passengers),
  },
  {
    label: 'Average load factor',
    note: 'seated passengers / seats',
    value: (s) => percent(s.load_factor),
  },
  {
    label: 'Children and infants',
    note: 'share of all passengers',
    value: (s) => percent(s.child_infant_ratio),
  },
]

export function SummaryCards({ summary, isUpdating, hasError }: Props) {
  return (
    <Paper
      withBorder
      radius="md"
      component="section"
      aria-label="Summary"
      className={classes.strip}
    >
      {CARDS.map(({ label, note, value }) => (
        <div key={label} className={classes.cell}>
          <Text size="sm" c="dimmed">
            {label}
          </Text>
          {summary || hasError ? (
            <Text fz={{ base: 22, sm: 28 }} fw={600} lh={1.3} opacity={isUpdating ? 0.55 : 1}>
              {summary && !hasError ? value(summary) : '–'}
            </Text>
          ) : (
            <Skeleton height={28} width="60%" my={4} />
          )}
          <Text size="xs" c="dimmed">
            {note}
          </Text>
        </div>
      ))}
    </Paper>
  )
}
