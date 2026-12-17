import { expect, it } from 'vitest'
import { explainNoResults } from './noResults'

const range = { min: '2022-01-01', max: '2024-12-31' }

it('names the most likely reason', () => {
  expect(explainNoResults({ dep: 'AYT', arr: 'AYT' }, range).reason).toMatch(/same airport/)
  expect(explainNoResults({ date: '2025-01-08', window_days: 7 }, range).reason).toMatch(
    /only flights from .*2022 to .*2024/,
  )
  expect(explainNoResults({ min_total: 900 }, range).reason).toMatch(/Remove one/)
})

it('offers more days only when that can help', () => {
  const canWiden = (filters: Parameters<typeof explainNoResults>[0]) =>
    explainNoResults(filters, range).canWidenDates
  expect(canWiden({ date: '2023-02-16' })).toBe(true)
  expect(canWiden({ date: '2023-02-16', window_days: 7 })).toBe(false)
  expect(canWiden({ date: '2026-02-16' })).toBe(false)
  expect(canWiden({ dep: 'DUS' })).toBe(false)
})
