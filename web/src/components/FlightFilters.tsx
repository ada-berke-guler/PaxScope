import {
  Button,
  NumberInput,
  Paper,
  Select,
  Text,
  Title,
  UnstyledButton,
  type ComboboxItem,
  type OptionsFilter,
} from '@mantine/core'
import { DatePickerInput } from '@mantine/dates'
import { IconChevronDown, IconFilterOff } from '@tabler/icons-react'
import { useRef, useState } from 'react'
import type { FlightFilters as Filters, Meta } from '../api/client'
import { filterSummary } from '../utils/filterSummary'
import { addDays, formatDate } from '../utils/format'
import { MAX_WINDOW_DAYS } from '../utils/searchState'
import classes from './FlightFilters.module.css'
import { FlightNoInput } from './FlightNoInput'
import { RangeFilter } from './RangeFilter'

interface Props {
  meta: Meta | undefined
  filters: Filters
  onChange: (changes: Partial<Filters>) => void
  canReset: boolean
  onReset: () => void
}

/** "Düsseldorf" and "dusseldorf" should find the same city. */
const fold = (text: string) =>
  text
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()

/** IATA code matches first, then city or airport name (A7). */
const airportSearch: OptionsFilter = ({ options, search }) => {
  const term = fold(search.trim())
  const rank = (o: ComboboxItem) => (fold(o.value).startsWith(term) ? 0 : 1)
  return (options as ComboboxItem[])
    .filter((o) => fold(o.label).includes(term))
    .sort((a, b) => rank(a) - rank(b))
}

/** Keeps an active filter visible when its code is unknown or the lists are not loaded yet. */
function withCurrent(options: ComboboxItem[], value: string | null | undefined): ComboboxItem[] {
  if (!value || options.some((o) => o.value === value)) return options
  return [...options, { value, label: value }]
}

/** A flight never lands where it took off, so the airport of the other field cannot be picked. */
const without = (options: ComboboxItem[], taken: string | null | undefined) =>
  options.map((o) => (o.value === taken ? { ...o, disabled: true } : o))

// The slider works in percent, the API and the URL in 0 to 1.
const toPercent = (ratio: number | null | undefined) =>
  ratio == null ? undefined : Math.round(ratio * 100)
const toRatio = (percent: number | undefined) => (percent === undefined ? undefined : percent / 100)

export function FlightFilters({ meta, filters, onChange, canReset, onReset }: Props) {
  const airports = (meta?.airports ?? []).map((a) => ({
    value: a.iata,
    label: [a.iata, a.city, a.name].filter(Boolean).join(' · '),
  }))
  const carriers = (meta?.carriers ?? []).map((c) => ({
    value: c.code,
    label: `${c.code} · ${c.name}`,
  }))
  const aircraft = (meta?.aircraft ?? []).map((a) => ({
    value: a.type_code,
    label: `${a.type_code} · ${a.name}`,
  }))
  // Infants sit on a lap, so a full flight can carry more passengers than seats.
  const maxSeats = Math.max(...(meta?.aircraft ?? []).map((a) => a.seats), 250)
  const maxTotal = Math.ceil((maxSeats * 1.1) / 10) * 10

  // Only matters on a phone. On wider screens the panel is always visible.
  const [opened, setOpened] = useState(false)
  const active = filterSummary(filters)
  const panel = useRef<HTMLDivElement>(null)

  const { date } = filters
  const windowDays = filters.window_days ?? 0
  const { min, max } = meta?.date_range ?? {}

  const select = (
    name: 'carrier' | 'dep' | 'arr' | 'aircraft',
    label: string,
    options: ComboboxItem[],
  ) => ({
    label,
    placeholder: 'Any',
    data: withCurrent(options, filters[name]),
    value: filters[name] ?? null,
    onChange: (value: string | null) => onChange({ [name]: value ?? undefined }),
    clearable: true,
    searchable: true,
    nothingFoundMessage: 'No match',
  })

  return (
    <Paper
      ref={panel}
      withBorder
      radius="md"
      p="md"
      component="section"
      aria-label="Filters"
      tabIndex={-1}
    >
      <div className={classes.header}>
        <Title order={2} size="h4" visibleFrom="sm">
          Filters
        </Title>
        <UnstyledButton
          className={classes.toggle}
          aria-expanded={opened}
          aria-controls="filter-panel"
          onClick={() => setOpened(!opened)}
        >
          <span className={classes.summary}>
            <Text component="span" display="block" fw={600}>
              Filters{active.length > 0 && ` (${active.length})`}
            </Text>
            <Text component="span" display="block" size="sm" c="dimmed">
              {active.join(', ') || 'Showing all flights'}
            </Text>
          </span>
          <IconChevronDown size={18} aria-hidden className={classes.chevron} />
        </UnstyledButton>
        {canReset && (
          <Button
            variant="subtle"
            size="compact-sm"
            className={classes.reset}
            leftSection={<IconFilterOff size={16} />}
            onClick={() => {
              onReset()
              // The button disappears, so the keyboard focus needs a new place.
              panel.current?.focus({ preventScroll: true })
            }}
          >
            Reset
          </Button>
        )}
      </div>
      <div id="filter-panel" className={classes.panel} data-open={opened || undefined}>
        <DatePickerInput
          label="Date"
          placeholder="Any"
          clearable
          value={date ?? null}
          onChange={(value) => onChange({ date: value ?? undefined })}
          valueFormat="DD MMM YYYY"
          minDate={min ?? undefined}
          maxDate={max ?? undefined}
          defaultDate={date ?? max ?? undefined}
        />
        <NumberInput
          label="± days"
          description={
            date && windowDays > 0
              ? `${formatDate(addDays(date, -windowDays))} to ${formatDate(addDays(date, windowDays))}`
              : undefined
          }
          inputWrapperOrder={['label', 'input', 'description']}
          disabled={!date}
          min={0}
          max={MAX_WINDOW_DAYS}
          clampBehavior="strict"
          allowDecimal={false}
          allowNegative={false}
          value={windowDays}
          onChange={(value) => onChange({ window_days: Number(value) })}
        />
        <Select
          {...select('dep', 'Departure', without(airports, filters.arr))}
          filter={airportSearch}
        />
        <Select
          {...select('arr', 'Arrival', without(airports, filters.dep))}
          filter={airportSearch}
        />
        <div className={classes.narrow}>
          <Select {...select('carrier', 'Carrier', carriers)} />
        </div>
        <div className={classes.narrow}>
          <FlightNoInput
            value={filters.flight_no ?? undefined}
            onChange={(flight_no) => onChange({ flight_no })}
          />
        </div>
        <div className={classes.narrow}>
          <Select {...select('aircraft', 'Aircraft', aircraft)} />
        </div>
        <div className={classes.range}>
          <RangeFilter
            label="Total passengers"
            max={maxTotal}
            step={5}
            low={filters.min_total ?? undefined}
            high={filters.max_total ?? undefined}
            format={String}
            onChange={(min_total, max_total) => onChange({ min_total, max_total })}
          />
        </div>
        <div className={classes.range}>
          <RangeFilter
            label="Load factor"
            max={100}
            step={1}
            low={toPercent(filters.min_lf)}
            high={toPercent(filters.max_lf)}
            format={(value) => `${value}%`}
            onChange={(low, high) => onChange({ min_lf: toRatio(low), max_lf: toRatio(high) })}
          />
        </div>
      </div>
    </Paper>
  )
}
