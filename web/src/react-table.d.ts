import type { RowData } from '@tanstack/react-table'

declare module '@tanstack/react-table' {
  // The type parameters must match the original declaration.
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  interface ColumnMeta<TData extends RowData, TValue> {
    /** Right-align the column */
    numeric?: boolean
    /** Tooltip on the column header */
    help?: string
  }
}
