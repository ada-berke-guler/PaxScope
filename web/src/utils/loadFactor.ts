/** Limits in percent: below `low` is a low load factor, `high` and above is a high one. */
export interface Thresholds {
  low: number
  high: number
}

export type LoadFactorLevel = 'low' | 'normal' | 'high'

export const DEFAULT_THRESHOLDS: Thresholds = { low: 60, high: 90 }

export function loadFactorLevel(ratio: number, { low, high }: Thresholds): LoadFactorLevel {
  // Compare the rounded percentage the table shows, so a row reading "90.0%" is never "below 90%".
  const percent = Math.round(ratio * 1000) / 10
  if (percent >= high) return 'high'
  return percent < low ? 'low' : 'normal'
}

/** Reads thresholds saved in the browser. Anything unusable falls back to the defaults. */
export function parseThresholds(json: string | undefined): Thresholds {
  try {
    const { low, high } = JSON.parse(json ?? '') as Partial<Thresholds>
    if (
      typeof low === 'number' &&
      typeof high === 'number' &&
      0 <= low &&
      low < high &&
      high <= 100
    )
      return { low, high }
  } catch {
    // not JSON
  }
  return DEFAULT_THRESHOLDS
}
