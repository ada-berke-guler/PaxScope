import { describe, expect, it } from 'vitest'
import { histogram, standing } from './distribution'

describe('histogram', () => {
  it('uses round bins that cover the group and the current flight', () => {
    const bins = histogram([101, 109, 110, 150], 178)
    expect(bins[0]).toEqual({ from: 100, to: 110, count: 2 })
    expect(bins[1]).toEqual({ from: 110, to: 120, count: 1 })
    expect(bins.at(-1)).toEqual({ from: 170, to: 180, count: 0 })
    expect(bins.reduce((sum, bin) => sum + bin.count, 0)).toBe(4)
  })

  it('works when all values are the same', () => {
    expect(histogram([80], 80)).toEqual([{ from: 80, to: 81, count: 1 }])
  })

  it('never makes more than 12 bins', () => {
    expect(histogram([0, 250], 100).length).toBeLessThanOrEqual(12)
    expect(histogram([0, 100], 50).length).toBeLessThanOrEqual(12)
  })
})

describe('standing', () => {
  it.each([
    [[1, 2, 3, 9], 5, true, 'Higher than 3 of 4 similar flights'],
    // Above the average of 5.2, but below most flights
    [[1, 1, 8, 8, 8], 6, true, 'Higher than 2 of 5 similar flights'],
    [[1, 7, 8, 9], 5, false, 'Lower than 3 of 4 similar flights'],
    [[9], 5, false, 'Lower than 1 of 1 similar flight'],
    [[5, 5], 5, false, 'Same as all similar flights'],
    [[5], 5, false, 'Same as the similar flight'],
  ])('%j, %d, above average %s: %s', (values, current, aboveAverage, text) => {
    expect(standing(values, current, aboveAverage)).toBe(text)
  })
})
