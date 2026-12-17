import {
  Button,
  NumberInput,
  Paper,
  Select,
  Text,
  Title,
  UnstyledButton,
  VisuallyHidden,
  type ComboboxItem,
  type OptionsFilter,
} from '@mantine/core'
import { DatePickerInput } from '@mantine/dates'
import { IconAdjustments, IconChevronDown, IconFilterOff } from '@tabler/icons-react'
import { useMediaQuery } from '@mantine/hooks'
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

/** The filters behind "More filters" */
const moreFilters = ({
  carrier,
  aircraft,
  min_total,
  max_total,
  min_lf,
  max_lf,
}: Filters): Filters => ({ carrier, aircraft, min_total, max_total, min_lf, max_lf })

const shortDate = (iso: string) => formatDate(iso).slice(5, 11)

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

  // A phone hides all filters behind one button, wider screens only the ones used less often.
  const isPhone = useMediaQuery('(max-width: 47.99em)', false, { getInitialValueInEffect: false })
  const [opened, setOpened] = useState(false)
  // A link with one of these filters must not hide why the list is short.
  const hiddenCount = filterSummary(moreFilters(filters)).length
  const [moreOpened, setMoreOpened] = useState(hiddenCount > 0)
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

  const resetButton = canReset && (
    <Button
      variant="subtle"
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
  )

  return (
    <Paper
      ref={panel}
      withBorder
      radius="md"
      component="section"
      aria-label="Filters"
      tabIndex={-1}
      className={classes.filters}
    >
      <VisuallyHidden>
        <Title order={2}>Filters</Title>
      </VisuallyHidden>
      {isPhone && (
        <div className={classes.header}>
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
          {resetButton}
        </div>
      )}
      <div id="filter-panel" className={classes.panel} hidden={isPhone && !opened}>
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
          label={
            <>
              ± days
              {date && windowDays > 0 && (
                <span className={classes.range}>
                  {shortDate(addDays(date, -windowDays))} to {shortDate(addDays(date, windowDays))}
                </span>
              )}
            </>
          }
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
        <FlightNoInput
          value={filters.flight_no ?? undefined}
          onChange={(flight_no) => onChange({ flight_no })}
        />
        {!isPhone && (
          <div className={classes.actions}>
            <Button
              variant="default"
              leftSection={<IconAdjustments size={16} />}
              aria-expanded={moreOpened}
              aria-controls="more-filters"
              onClick={() => setMoreOpened(!moreOpened)}
            >
              {moreOpened ? 'Fewer' : 'More'} filters{hiddenCount > 0 && ` (${hiddenCount})`}
            </Button>
            {resetButton}
          </div>
        )}
        <div id="more-filters" className={classes.more} hidden={!isPhone && !moreOpened}>
          <Select {...select('carrier', 'Carrier', carriers)} />
          <Select {...select('aircraft', 'Aircraft', aircraft)} />

          <RangeFilter
            label="Total passengers"
            max={maxTotal}
            step={5}
            low={filters.min_total ?? undefined}
            high={filters.max_total ?? undefined}
            format={String}
            onChange={(min_total, max_total) => onChange({ min_total, max_total })}
          />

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
