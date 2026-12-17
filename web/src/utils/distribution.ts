export interface Bin {
  from: number
  /** Not included */
  to: number
  count: number
}

const STEPS = [1, 2, 5, 10, 20, 50]
const MAX_BINS = 12

/**
 * Counts `values` in bins of a round width. The bins also cover `current`, the flight that the
 * group is compared with, but it is not counted.
 */
export function histogram(values: number[], current: number): Bin[] {
  const min = Math.min(current, ...values)
  const max = Math.max(current, ...values)
  const binCount = (step: number) => Math.floor(max / step) - Math.floor(min / step) + 1
  const step = STEPS.find((s) => binCount(s) <= MAX_BINS) ?? 100

  const first = Math.floor(min / step)
  const bins = Array.from({ length: binCount(step) }, (_, i) => ({
    from: (first + i) * step,
    to: (first + i + 1) * step,
    count: 0,
  }))
  for (const value of values) bins[Math.floor(value / step) - first]!.count += 1
  return bins
}

/**
 * Where a value stands in its group, e.g. "Higher than 34 of 40 similar flights". The direction
 * follows the average: "+3.8" next to "Lower than 19 of 32" is correct but reads like a mistake.
 */
export function standing(values: number[], current: number, aboveAverage: boolean): string {
  const below = values.filter((value) => value < current).length
  const above = values.filter((value) => value > current).length
  if (below === 0 && above === 0) {
    return values.length === 1 ? 'Same as the similar flight' : 'Same as all similar flights'
  }
  const [word, count] = aboveAverage ? ['Higher', below] : ['Lower', above]
  return `${word} than ${count} of ${values.length} similar ${values.length === 1 ? 'flight' : 'flights'}`
}
