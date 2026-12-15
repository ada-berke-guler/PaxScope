const dateFormat = new Intl.DateTimeFormat('en-GB', {
  weekday: 'short',
  day: '2-digit',
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
})
const numberFormat = new Intl.NumberFormat('en-GB')

/** "2023-02-16" -> "Thu, 16 Feb 2023". Read and shown as UTC, so no time zone can shift the day. */
export function formatDate(iso: string): string {
  return dateFormat.format(new Date(`${iso}T00:00:00Z`))
}

export function formatNumber(value: number): string {
  return numberFormat.format(value)
}

/** 0.8714 -> "87.1%" */
export function formatPercent(ratio: number): string {
  return `${(ratio * 100).toFixed(1)}%`
}
