import { Anchor, Box, Skeleton, Table, Text, Tooltip, UnstyledButton } from '@mantine/core'
import { IconArrowDown, IconArrowUp, IconArrowsSort, IconChartHistogram } from '@tabler/icons-react'
import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  useReactTable,
  type SortingState,
} from '@tanstack/react-table'
import { useEffect, useRef, useState } from 'react'
import type { Flight, SortField } from '../api/client'
import { formatDate, formatPercent } from '../utils/format'
import { loadFactorLevel, type Thresholds } from '../utils/loadFactor'
import type { Sort } from '../utils/searchState'
import classes from './FlightTable.module.css'
import loadFactorClasses from './LoadFactor.module.css'
import { LoadFactorMark } from './LoadFactorMark'

interface Props {
  /** undefined while the first page is loading */
  flights: Flight[] | undefined
  /** True while older rows are shown and new ones are on their way */
  isUpdating: boolean
  sort: Sort
  onSortChange: (sort: Sort) => void
  /** Load factors are colored by these limits (U4) */
  thresholds: Thresholds
  /** Type code -> full name, empty while loading */
  aircraftNames: ReadonlyMap<string, string>
  /** A flight number was clicked (A4) */
  onSelect: (flightId: number) => void
}

const SKELETON_ROWS = 12
const LOAD_FACTOR_HELP = '(male + female + child) / seats. Infants have no seat and are excluded.'

const column = createColumnHelper<Flight>()

// Column ids are the sort names of the API. "satisfies" makes a typo a compile error.
const id = <T extends SortField>(field: T) => field satisfies SortField

const columns = [
  column.accessor('carrier', {
    id: id('carrier'),
    header: 'Carrier',
    cell: ({ row, getValue }) => <span title={row.original.carrier_name}>{getValue()}</span>,
    meta: { wideOnly: true },
  }),
  column.accessor('flight_no', {
    id: id('flight_no'),
    header: 'Flight',
    // A real button, so it also works with the keyboard. A click handler on the row would not.
    cell: ({ row: { original: flight }, getValue, table }) => (
      <Anchor
        component="button"
        type="button"
        size="sm"
        className={classes.flight}
        aria-label={`${getValue()}, similar flights to ${flight.carrier} ${getValue()} on ${formatDate(flight.date)}`}
        onClick={() => table.options.meta!.onSelect(flight.id)}
      >
        <Box component="span" hiddenFrom="sm">
          {flight.carrier}{' '}
        </Box>
        {getValue()}
        <IconChartHistogram size={14} aria-hidden className={classes.compare} />
        {/* Takes the place of the columns a phone has no room for. */}
        <Text component="span" size="xs" c="dimmed" hiddenFrom="sm" className={classes.route}>
          {flight.dep} to {flight.arr}
        </Text>
      </Anchor>
    ),
  }),
  column.accessor('dep', { id: id('dep'), header: 'Dep', meta: { wideOnly: true } }),
  column.accessor('arr', { id: id('arr'), header: 'Arr', meta: { wideOnly: true } }),
  column.accessor('date', {
    id: id('date'),
    header: 'Date',
    cell: ({ getValue }) => {
      const [weekday, date] = formatDate(getValue()).split(', ')
      return (
        <>
          <span className={classes.weekday}>{weekday}, </span>
          {date}
        </>
      )
    },
  }),
  column.accessor('aircraft', {
    id: id('aircraft'),
    header: 'Aircraft',
    cell: ({ getValue, table }) => {
      const name = table.options.meta!.aircraftNames.get(getValue())
      return (
        <span title={name}>
          {getValue()}
          {name && <span className={classes.aircraftName}>{name}</span>}
        </span>
      )
    },
    meta: { wideOnly: true },
  }),
  ...(
    [
      ['male', 'Male'],
      ['female', 'Female'],
      ['child', 'Child'],
      ['infant', 'Infant'],
      ['total', 'Total'],
    ] as const
  ).map(([field, header]) =>
    column.accessor(field, {
      id: id(field),
      header,
      meta: { numeric: true, wideOnly: field !== 'total' },
    }),
  ),
  column.accessor('load_factor', {
    id: id('load_factor'),
    header: 'Load factor',
    cell: ({ getValue, table }) => {
      const { thresholds } = table.options.meta!
      return (
        <span className={classes.loadFactor}>
          <LoadFactorMark level={loadFactorLevel(getValue(), thresholds)} />
          {formatPercent(getValue())}
        </span>
      )
    },
    meta: { numeric: true, help: LOAD_FACTOR_HELP, isLoadFactor: true },
  }),
]

export function FlightTable({
  flights,
  isUpdating,
  sort,
  onSortChange,
  thresholds,
  aircraftNames,
  onSelect,
}: Props) {
  const sorting: SortingState = [{ id: sort.field, desc: sort.order === 'desc' }]

  // eslint-disable-next-line react-hooks/incompatible-library -- no React Compiler in this project
  const table = useReactTable({
    data: flights ?? [],
    columns,
    meta: { thresholds, aircraftNames, onSelect },
    getRowId: (flight) => String(flight.id),
    getCoreRowModel: getCoreRowModel(),
    // The server sorts and pages 150,000 flights. The table only reports what was clicked.
    manualSorting: true,
    manualPagination: true,
    enableSortingRemoval: false,
    sortDescFirst: false,
    state: { sorting },
    onSortingChange: (updater) => {
      const next = (typeof updater === 'function' ? updater(sorting) : updater)[0]
      if (next) onSortChange({ field: next.id as SortField, order: next.desc ? 'desc' : 'asc' })
    },
  })

  // Another page or order starts at its first row, not where the last one was left.
  const scroll = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (scroll.current) scroll.current.scrollTop = 0
  }, [flights])

  // Fades the lower edge while there are more rows below it.
  const [hasMore, setHasMore] = useState(false)
  useEffect(() => {
    const element = scroll.current!
    const update = () =>
      setHasMore(element.scrollHeight - element.clientHeight - element.scrollTop > 4)
    const observer = new ResizeObserver(update)
    observer.observe(element)
    observer.observe(element.firstElementChild!)
    element.addEventListener('scroll', update, { passive: true })
    return () => {
      observer.disconnect()
      element.removeEventListener('scroll', update)
    }
  }, [])

  return (
    <div className={classes.frame} data-more={hasMore || undefined}>
      <div ref={scroll} className={classes.scroll}>
        <Table
          className={`${classes.table} ${classes.flights}`}
          verticalSpacing="xs"
          stickyHeader
          highlightOnHover={Boolean(flights)}
          aria-busy={isUpdating || flights === undefined}
        >
          <Table.Thead>
            {table.getHeaderGroups().map((group) => (
              <Table.Tr key={group.id}>
                {group.headers.map((header) => {
                  const { meta } = header.column.columnDef
                  const sorted = header.column.getIsSorted()
                  const Icon =
                    sorted === 'asc'
                      ? IconArrowUp
                      : sorted === 'desc'
                        ? IconArrowDown
                        : IconArrowsSort
                  return (
                    <Table.Th
                      key={header.id}
                      visibleFrom={meta?.wideOnly ? 'sm' : undefined}
                      ta={meta?.numeric ? 'right' : undefined}
                      aria-sort={
                        sorted === 'asc'
                          ? 'ascending'
                          : sorted === 'desc'
                            ? 'descending'
                            : undefined
                      }
                    >
                      <Tooltip
                        label={meta?.help}
                        disabled={!meta?.help}
                        events={{ hover: true, focus: true, touch: true }}
                        multiline
                        w={240}
                      >
                        <UnstyledButton
                          fz="sm"
                          className={classes.sortButton}
                          onClick={header.column.getToggleSortingHandler()}
                        >
                          {flexRender(header.column.columnDef.header, header.getContext())}
                          <Icon
                            size={14}
                            aria-hidden
                            className={classes.sortIcon}
                            data-inactive={!sorted || undefined}
                          />
                        </UnstyledButton>
                      </Tooltip>
                    </Table.Th>
                  )
                })}
              </Table.Tr>
            ))}
          </Table.Thead>
          <Table.Tbody className={isUpdating ? classes.updating : undefined}>
            {flights === undefined &&
              Array.from({ length: SKELETON_ROWS }, (_, row) => (
                <Table.Tr key={row}>
                  {columns.map((column, cell) => (
                    <Table.Td key={cell} visibleFrom={column.meta?.wideOnly ? 'sm' : undefined}>
                      <Skeleton height={20} />
                    </Table.Td>
                  ))}
                </Table.Tr>
              ))}
            {table.getRowModel().rows.map((row) => (
              <Table.Tr key={row.id}>
                {row.getVisibleCells().map((cell) => {
                  const { meta } = cell.column.columnDef
                  return (
                    <Table.Td
                      key={cell.id}
                      ta={meta?.numeric ? 'right' : undefined}
                      visibleFrom={meta?.wideOnly ? 'sm' : undefined}
                      {...(meta?.isLoadFactor && {
                        className: loadFactorClasses.cell,
                        'data-level': loadFactorLevel(row.original.load_factor, thresholds),
                      })}
                    >
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </Table.Td>
                  )
                })}
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </div>
    </div>
  )
}
