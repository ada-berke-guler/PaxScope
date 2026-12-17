# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

An analyst in the operations or commercial team of a holiday airline, usually at a desk with a wide screen. They look up one flight or a small set of flights and judge whether the numbers are normal.

Secondary: people reviewing the project as a portfolio piece. They open the live demo without a login and spend a short time on it, some of them on a phone.

## Product Purpose

PaxScope shows passenger figures and load factor per flight, and answers three questions:

1. How many passengers were on the flights of a given day, and how do they split into adults, children and infants?
2. How full is this flight in the week before and after?
3. Is this flight normal compared with similar flights on the same route?

Success: each question is answered in one short search, and the search can be shared as a link.

## Positioning

Flight-level data whose totals match the official monthly Eurostat figures exactly, with the line between real and simulated data always visible.

## Capabilities and Constraints

- Search by date with a window of 0 to 7 days, carrier, flight number, departure, arrival, aircraft, passenger range and load factor range.
- Table with 12 columns, sorting and paging on the server (50 rows), summary cards, CSV export.
- Similar flights panel by route, flight number or weekday, with the deviation from the group average.
- Filters, sorting, page and the open flight live in the URL. Load factor limits live in localStorage.
- Load factor = (male + female + child) / seats. Infants have no seat and are excluded.
- Flights with 0 passengers exist in the data on purpose.
- Built with React 19, Mantine 9 and TanStack Table. Interface language: English.
- No login, no roles.

## Brand Commitments

- Name: PaxScope. Independent work: no material, terms or look from any real airline.
- Airlines in the data are fictional.

## Evidence on Hand

- Real: monthly route totals (Eurostat), airports (OurAirports).
- Simulated: individual flights, flight numbers and passenger mix.
- There are no customers, testimonials or usage figures. Do not invent any.

## Product Principles

1. Simulated data must never look real. The label stays visible, even when the API fails.
2. The table is the product. Everything else helps to reach it or to read it.
3. A number comes with what is needed to judge it: a limit, an average or a definition.
4. Every search is a link.

## Accessibility & Inclusion

- Load factor levels use blue and yellow plus a triangle mark, so they work with color blindness.
- Everything can be done with the keyboard.
- Open decision: WCAG 2.2 AA as the formal target.
