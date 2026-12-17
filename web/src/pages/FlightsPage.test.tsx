import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { Flight, FlightSummary, SimilarFlights } from '../api/client'
import { createWrapper } from '../test/wrapper'
import { FlightsPage } from './FlightsPage'

// The API client takes fetch when it is imported, so the fake must be in place before that.
const fetchMock = vi.hoisted(() => {
  const mock = vi.fn<(request: Request) => Promise<Response>>()
  globalThis.fetch = mock as unknown as typeof fetch
  return mock
})

const flight = (id: number, changes: Partial<Flight> = {}): Flight => ({
  id,
  carrier: 'AR7',
  carrier_name: 'Aurelia Air',
  flight_no: String(1000 + id),
  dep: 'DUS',
  arr: 'AYT',
  date: '2023-02-16',
  aircraft: '738',
  seats: 200,
  male: 70,
  female: 70,
  child: 20,
  infant: 2,
  total: 162,
  load_factor: 0.8,
  is_synthetic: true,
  ...changes,
})

const group = (changes: Partial<FlightSummary> = {}): FlightSummary => ({
  total_flights: 2,
  total_passengers: 340,
  avg_passengers: 170,
  load_factor: 0.842,
  child_infant_ratio: 0.1,
  ...changes,
})

const similar = (id: number, changes: Partial<SimilarFlights> = {}): SimilarFlights => ({
  flight: flight(id),
  by: 'route',
  date_from: '2023-02-09',
  date_to: '2023-02-23',
  group: group(),
  deviation: { total: -8, load_factor: -0.042 },
  items: [flight(101), flight(102, { load_factor: 0.95 })],
  ...changes,
})

let answerSimilar: (id: number) => SimilarFlights | undefined

/** Addresses of the requests for similar flights */
const similarRequests = () =>
  fetchMock.mock.calls.map(([r]) => new URL(r.url)).filter((u) => u.pathname.endsWith('/similar'))

beforeEach(() => {
  answerSimilar = (id) => similar(id)
  fetchMock.mockReset()
  fetchMock.mockImplementation(async (request) => {
    const { pathname } = new URL(request.url)
    const id = /^\/flights\/(\d+)\/similar$/.exec(pathname)?.[1]
    const body = id
      ? answerSimilar(Number(id))
      : {
          '/flights': { items: [flight(1), flight(2)], total: 2, page: 1, page_size: 50 },
          '/flights/summary': group(),
          '/meta': {
            carriers: [],
            aircraft: [],
            airports: [],
            date_range: { min: '2022-01-01', max: '2024-12-31' },
            total_flights: 2,
            is_synthetic: true,
            notice: '',
          },
        }[pathname]
    return body ? Response.json(body) : Response.json({ detail: 'Not found' }, { status: 404 })
  })
})

function open(search = '') {
  window.history.replaceState(null, '', `/${search}`)
  render(<FlightsPage />, { wrapper: createWrapper() })
  return userEvent.setup()
}

describe('similar flights', () => {
  it('opens with the keyboard and shows the deviation', async () => {
    const user = open('?dep=DUS')
    const button = await screen.findByRole('button', { name: /similar flights to AR7 1001/ })
    button.focus()
    await user.keyboard('{Enter}')

    const drawer = await screen.findByRole('dialog', { name: 'Similar flights' })
    expect(window.location.search).toBe('?dep=DUS&flight=1')
    await within(drawer).findByText('AR7 1001, DUS to AYT')
    const passengers = within(drawer).getByRole('group', { name: 'Passengers' })
    expect(passengers.textContent).toContain('162−8.0')
    expect(passengers.textContent).toContain('170.0')
    const loadFactor = within(drawer).getByRole('group', { name: 'Load factor' })
    expect(loadFactor.textContent).toContain('80.0%−4.2 points')
    expect(within(drawer).getByText('AR7 1102')).toBeTruthy()
  })

  it('does not send the opened flight as a filter', async () => {
    open('?dep=DUS&flight=1')
    await screen.findByText('AR7 1001, DUS to AYT')
    const others = fetchMock.mock.calls
      .map(([r]) => new URL(r.url))
      .filter((u) => !u.pathname.endsWith('/similar'))
    expect(others.length).toBeGreaterThan(0)
    expect(others.some((u) => u.searchParams.has('flight'))).toBe(false)
  })

  it('loads nothing while closed', async () => {
    open()
    await screen.findByRole('button', { name: /similar flights to AR7 1001/ })
    expect(similarRequests()).toEqual([])
  })

  it('asks again for another criterion and window', async () => {
    const user = open('?flight=1')
    await user.click(await screen.findByRole('radio', { name: 'Weekday' }))
    const days = within(screen.getByRole('dialog')).getByRole('textbox', { name: /days/ })
    await user.clear(days)
    await user.type(days, '3')
    await waitFor(() =>
      expect(Object.fromEntries(similarRequests().at(-1)!.searchParams)).toEqual({
        by: 'weekday',
        window_days: '3',
      }),
    )
  })

  it('says so when there are no similar flights', async () => {
    answerSimilar = (id) =>
      similar(id, {
        items: [],
        deviation: null,
        group: group({
          total_flights: 0,
          total_passengers: 0,
          avg_passengers: null,
          load_factor: null,
          child_infant_ratio: null,
        }),
      })
    open('?flight=1')
    expect(await screen.findByText('No similar flights in this period')).toBeTruthy()
  })

  it('shows an error for a flight that does not exist, and the table still works', async () => {
    answerSimilar = () => undefined
    open('?flight=999')
    expect(await screen.findByText('Could not load the similar flights')).toBeTruthy()
    expect(await screen.findByText('1001')).toBeTruthy()
  })

  it('closes and removes the flight from the URL', async () => {
    const user = open('?dep=DUS&flight=1')
    await user.click(await screen.findByRole('button', { name: 'Close similar flights' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(window.location.search).toBe('?dep=DUS')
  })
})

it('names the active filters on the button that opens the panel', async () => {
  const user = open('?dep=DUS&max_lf=0.6')
  const button = screen.getByRole('button', { name: /^Filters \(2\)/ })
  expect(button.textContent).toContain('from DUS, load factor up to 60%')
  expect(button.getAttribute('aria-expanded')).toBe('false')
  await user.click(button)
  expect(button.getAttribute('aria-expanded')).toBe('true')
})

it('links to the CSV file of the current search', async () => {
  open('?dep=DUS&sort=total&page=1&flight=1')
  const link = await screen.findByText('Export CSV')
  expect(link.closest('a')!.href).toMatch(/\/flights\/export\.csv\?dep=DUS&sort=total$/)
})
