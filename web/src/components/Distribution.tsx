import { Group, Text, Tooltip } from '@mantine/core'
import { histogram, standing } from '../utils/distribution'
import classes from './Distribution.module.css'

interface Props {
  /** The similar flights, without the flight itself */
  values: number[]
  /** The flight that is compared with them */
  current: number
  /** The card above shows a positive difference from the average */
  aboveAverage: boolean
  unit?: string
}

/**
 * Shows if a deviation is unusual: the spread of the similar flights, with this flight marked.
 * The exact values are in the table below it, so the bars are no tab stops.
 */
export function Distribution({ values, current, aboveAverage, unit = '' }: Props) {
  const bins = histogram(values, current)
  const highest = Math.max(...bins.map((bin) => bin.count))
  const start = bins[0]!.from
  const end = bins.at(-1)!.to
  const summary = standing(values, current, aboveAverage)

  return (
    <div>
      <Text size="xs" fw={500} mt={4} mb={6}>
        {summary}
      </Text>
      <div
        className={classes.plot}
        role="img"
        aria-label={`Similar flights between ${Math.min(...values)}${unit} and ${Math.max(...values)}${unit}, this flight ${current}${unit}`}
      >
        {bins.map(({ from, to, count }) => (
          <Tooltip
            key={from}
            label={`${from}${unit} to under ${to}${unit}: ${count} ${count === 1 ? 'flight' : 'flights'}`}
            position="bottom"
            events={{ hover: true, focus: false, touch: true }}
          >
            <div className={classes.bin}>
              {count > 0 && (
                // A single flight among hundreds must still be visible.
                <div
                  className={classes.bar}
                  style={{ height: `max(2px, ${(count / highest) * 100}%)` }}
                />
              )}
            </div>
          </Tooltip>
        ))}
        <div
          className={classes.marker}
          style={{ left: `${((current - start) / (end - start)) * 100}%` }}
        />
      </div>
      <Text size="xs" c="dimmed" component="div" className={classes.axis} aria-hidden>
        <span>
          {start}
          {unit}
        </span>
        <span>
          {end}
          {unit}
        </span>
      </Text>
    </div>
  )
}

/** One key for all distributions of a page */
export function DistributionKey() {
  return (
    <Group gap="md" aria-hidden>
      <Text size="xs" c="dimmed">
        <span className={classes.key} data-current />
        This flight
      </Text>
      <Text size="xs" c="dimmed">
        <span className={classes.key} />
        Similar flights
      </Text>
    </Group>
  )
}
