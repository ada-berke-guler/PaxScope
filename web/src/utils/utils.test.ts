import { describe, expect, it } from 'vitest'
import { csvExportUrl } from './csvExport'
import { addDays, formatDate, formatPercent, formatSigned } from './format'
import { DEFAULT_THRESHOLDS, loadFactorLevel, parseThresholds } from './loadFactor'

describe('dates', () => {
  it('shows the calendar day, whatever the time zone', () => {
    // Guard: the test run must really be west of UTC, otherwise this test proves nothing.
    expect(new Date('2023-02-16T00:00:00Z').getDate()).toBe(15)
    expect(formatDate('2023-02-16')).toBe('Thu, 16 Feb 2023')
  })

  it.each([
    ['2023-02-16', 7, '2023-02-23'],
    ['2024-02-28', 1, '2024-02-29'],
    ['2023-01-01', -1, '2022-12-31'],
    ['2023-03-11', 2, '2023-03-13'], // the clocks change on 12 March in New York
  ])('%s %i days', (from, days, to) => {
    expect(addDays(from, days)).toBe(to)
  })
})

describe('numbers', () => {
  it('formats a ratio as a percentage', () => {
    expect(formatPercent(0.8714)).toBe('87.1%')
  })

  it.each([
    [4.26, '+4.3'],
    [-4.26, '−4.3'],
    [0, '0.0'],
    [-0.04, '0.0'],
  ])('shows the difference %d as %s', (value, text) => {
    expect(formatSigned(value)).toBe(text)
  })
})

describe('loadFactorLevel', () => {
  it.each([
    [0.599, 'low'],
    [0.6, 'normal'],
    [0.899, 'normal'],
    [0.9, 'high'],
    [0.8996, 'high'], // reads "90.0%" in the table
    [0.5996, 'normal'], // reads "60.0%"
    [0, 'low'],
    [1, 'high'],
  ])('%d is %s', (ratio, level) => {
    expect(loadFactorLevel(ratio, DEFAULT_THRESHOLDS)).toBe(level)
  })
})

describe('parseThresholds', () => {
  it('reads saved limits', () => {
    expect(parseThresholds('{"low":40,"high":75}')).toEqual({ low: 40, high: 75 })
  })

  it.each([
    undefined,
    '',
    'not json',
    'null',
    '{}',
    '{"low":"40","high":75}',
    '{"low":80,"high":40}',
    '{"low":-1,"high":40}',
    '{"low":40,"high":101}',
  ])('falls back to the defaults for %s', (json) => {
    expect(parseThresholds(json)).toEqual(DEFAULT_THRESHOLDS)
  })
})

describe('csvExportUrl', () => {
  it('has the filters and the sort order, but no page', () => {
    const url = new URL(
      csvExportUrl(
        { date: '2023-02-16', window_days: 7, dep: 'DUS', carrier: undefined },
        { field: 'total', order: 'desc' },
      ),
    )
    expect(url.pathname).toBe('/flights/export.csv')
    expect(Object.fromEntries(url.searchParams)).toEqual({
      date: '2023-02-16',
      window_days: '7',
      dep: 'DUS',
      sort: 'total',
      order: 'desc',
    })
  })

  it('has no query without filters', () => {
    expect(csvExportUrl({}, { field: 'date', order: 'asc' })).toMatch(/\/flights\/export\.csv$/)
  })
})
