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

/** Calendar arithmetic in UTC, so daylight saving changes cannot skip or repeat a day. */
export function addDays(iso: string, days: number): string {
  const date = new Date(`${iso}T00:00:00Z`)
  date.setUTCDate(date.getUTCDate() + days)
  return date.toISOString().slice(0, 10)
}

export function formatNumber(value: number): string {
  return numberFormat.format(value)
}

/** For differences: 4.25 -> "+4.3", -4.25 -> "−4.3". A difference that rounds to zero has no sign. */
export function formatSigned(value: number): string {
  const digits = Math.abs(value).toFixed(1)
  if (digits === '0.0') return digits
  return `${value > 0 ? '+' : '−'}${digits}`
}

/** 0.8714 -> "87.1%" */
export function formatPercent(ratio: number): string {
  return `${(ratio * 100).toFixed(1)}%`
}
