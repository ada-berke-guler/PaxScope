import type { RowData } from '@tanstack/react-table'
import type { Thresholds } from './utils/loadFactor'

declare module '@tanstack/react-table' {
  // The type parameters must match the original declaration.
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  interface ColumnMeta<TData extends RowData, TValue> {
    /** Right-align the column */
    numeric?: boolean
    /** Tooltip on the column header */
    help?: string
    /** Hidden on phones. The flight cell or the similar flights panel shows the value there. */
    wideOnly?: boolean
    /** Color the cell by load factor level */
    isLoadFactor?: boolean
  }

  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  interface TableMeta<TData extends RowData> {
    thresholds: Thresholds
    /** Type code -> full name, empty while loading */
    aircraftNames: ReadonlyMap<string, string>
    onSelect: (flightId: number) => void
  }
}
