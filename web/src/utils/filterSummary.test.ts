import { describe, expect, it } from 'vitest'
import { filterSummary } from './filterSummary'

describe('filterSummary', () => {
  it('is empty without filters', () => {
    expect(filterSummary({})).toEqual([])
  })

  it('names the date window and the airports', () => {
    expect(filterSummary({ date: '2023-07-16', window_days: 7, dep: 'DUS', arr: 'AYT' })).toEqual([
      'Sun, 16 Jul 2023 ± 7 days',
      'from DUS',
      'to AYT',
    ])
  })

  it('counts a range once and keeps a limit of 0', () => {
    expect(filterSummary({ min_total: 100, max_total: 150, max_lf: 0 })).toEqual([
      'passengers 100 to 150',
      'load factor up to 0%',
    ])
    expect(filterSummary({ min_lf: 0.57 })).toEqual(['load factor 57% or more'])
  })
})
