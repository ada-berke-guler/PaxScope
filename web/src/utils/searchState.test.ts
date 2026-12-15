import { describe, expect, it } from 'vitest'
import { parseSearch, toSearch } from './searchState'

const parse = (search: string) => parseSearch(new URLSearchParams(search))
/** Only the filters that are set */
const filters = (search: string) =>
  Object.fromEntries(Object.entries(parse(search).filters).filter(([, v]) => v !== undefined))

describe('parseSearch', () => {
  it('gives the defaults for an empty URL', () => {
    expect(filters('')).toEqual({})
    expect(parse('')).toMatchObject({ sort: { field: 'date', order: 'asc' }, page: 1 })
    expect(parse('').flight).toBeUndefined()
  })

  it('accepts lower case codes', () => {
    expect(filters('carrier=ar7&dep=dus')).toEqual({ carrier: 'AR7', dep: 'DUS' })
  })

  it.each([
    'date=2023-02-30',
    'date=16.02.2023',
    'date=0000-01-01',
    'window_days=3', // needs a date
    'carrier=A',
    'flight_no=12345',
    'flight_no=12a',
    'dep=DUSS',
    'aircraft=7',
    'min_total=-5',
    'max_total=1001',
    'min_total=100&max_total=50',
    'min_lf=1.5',
    'min_lf=0.9&max_lf=0.5',
    'unknown=1',
  ])('drops %s', (search) => {
    expect(filters(search)).toEqual({})
  })

  it('keeps the valid filters next to an invalid one', () => {
    expect(filters('date=2023-02-16&window_days=9&dep=DUS')).toEqual({
      date: '2023-02-16',
      dep: 'DUS',
    })
  })

  it.each(['sort=constructor', 'sort=', 'order=up', 'page=0', 'page=-1', 'page=x'])(
    'uses the default for %s',
    (search) => {
      expect(parse(search)).toEqual(parse(''))
    },
  )

  it.each(['flight=0', 'flight=-1', 'flight=abc', 'flight=9007199254740992'])(
    'opens no flight for %s',
    (search) => {
      expect(parse(search).flight).toBeUndefined()
    },
  )

  it('keeps the opened flight out of the filters, they are sent to the API', () => {
    expect(parse('flight=12').flight).toBe(12)
    expect(filters('flight=12')).toEqual({})
  })
})

describe('toSearch', () => {
  it.each([
    '',
    'date=2023-02-16&window_days=7&carrier=AR7&flight_no=1100&dep=DUS&arr=AYT&aircraft=738' +
      '&min_total=50&max_total=180&min_lf=0.5&max_lf=0.95&sort=total&order=desc&page=3&flight=12',
    'min_total=0&min_lf=0', // zero is a value, not "no limit"
  ])('gives back the same URL: %s', (search) => {
    expect(toSearch(parse(search)).toString()).toBe(search)
  })

  it('leaves out the defaults', () => {
    expect(
      toSearch(parse('sort=date&order=asc&page=1&date=2023-02-16&window_days=0')).toString(),
    ).toBe('date=2023-02-16')
  })

  it('drops the window together with the date', () => {
    const state = parse('date=2023-02-16&window_days=7')
    state.filters.date = undefined
    expect(toSearch(state).size).toBe(0)
  })
})
