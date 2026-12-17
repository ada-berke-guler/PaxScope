---
name: PaxScope
description: Passenger figures and load factor per flight
colors:
  accent: "#0b7285"
  accent-dark: "#3bc9db"
  load-high: "#1971c2"
  load-high-dark: "#338ced"
  load-low: "#c2255c"
  load-low-dark: "#f06595"
  strip: "#0e6374"
  strip-dark: "#15495a"
  surface: "#ffffff"
  surface-dark: "#1f2b30"
  page: "#eef3f4"
  page-dark: "#162024"
  header: "#0a4753"
  header-dark: "#0b3038"
  text-muted: "#5c656e"
  text-muted-dark: "#a5b1b5"
  field-border: "#ced4da"
  field-border-dark: "#3d4d53"
typography:
  headline:
    fontFamily: "Hanken Grotesk Variable, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif"
    fontWeight: 700
  figure:
    fontSize: "28px"
    fontWeight: 600
    lineHeight: 1.3
  body:
    fontSize: "14px"
  label:
    fontSize: "12px"
spacing:
  md: "16px"
---

# Design System: PaxScope

Recorded from the code on 2026-12-17. It describes what exists.

## Overview

A quiet working tool on Mantine 9. A dark petrol header names the product, white panels with thin borders lie on a pale blue-gray page, and there is one cyan accent. Dark mode uses grays with a hint of the same petrol. Color is kept for load factor, the one value that needs judging. Light and dark follow the system setting.

## Colors

- **Accent** (cyan 9, dark: cyan 6): links, sliders, the active page. Dark mode links use the lighter #3bc9db.
- **High load factor** (#1971c2, dark #338ced): mark, with a 14% tint on the load factor cell (dark 24%).
- **Low load factor** (rose, #c2255c, dark #f06595): mark, with a 15% tint on the load factor cell (dark 22%). Orange, coral and yellow were tried and turn brown or clash with the petrol.
- **Header** (#0a4753, dark #0b3038): only the band at the top.
- **Muted text** (#5c656e, dark #a5b1b5): labels, notes and hints.

**The Two Signals Rule.** Blue and rose mean load factor and nothing else. The "Simulated" badge is petrol on white, like the logo.

**The Readable Gray Rule.** All text, placeholders included, has at least 4.5:1 contrast in both themes. The Mantine defaults do not, so `AppProviders.tsx` overrides them.

## Typography

Hanken Grotesk at all sizes, served from the app itself. The title is an h1, Filters and Flights are h2 headings (Mantine size h4). Numbers in tables use `tabular-nums`. Big figures are 28px, 22px on phones.

## Layout

One centered column (Mantine container `xl`, 1288px of content) with 16px gaps, in this order: filters, summary, Flights heading with export, legend, table, paging. The header band spans the full width. From 992px wide and 600px high the page fills the window and only the table scrolls, with rows of 33px. Its lower edge fades while there are more rows below. Smaller screens scroll the page. Date, ± days, departure, arrival and flight number are always visible, the other filters are behind "More filters", which starts open when a link uses one of them. Phones hide all filters behind one button. The table shows 12 columns from 768px and scrolls sideways where 960px do not fit. Phones get 4 columns (flight with route, date, total, load factor) and never scroll sideways.

## Elevation & Depth

Flat. Panels are separated by a 1px border. Only popovers, dropdowns and the drawer have a shadow.

## Shapes

Panels use the Mantine `md` radius, controls the default radius, legend swatches `sm`.

## Components

- **Logo:** three rising columns and a plane that climbs above them with a clear gap. Petrol on white in the header, white on cyan 9 as the favicon.
- **Filter panel:** bordered panel with 7 fields and 2 range sliders. Reset is next to "More filters" and only there when something is set. Sliders at "Any" are gray. On phones it starts closed, and its button names the active filters. Sliders search on release, the flight number 400 ms after typing.
- **Summary strip:** petrol, one step lighter than the header (#0e6374, dark #15495a), four cells divided by thin lines, white figures and #d3e8ec labels. Muted label, big figure, muted note. In the fixed layout the figure (30px) stands to the right of label and note. Old values fade to 55% while new ones load.
- **Flight table:** sort button in every header, sticky header, row hover, numbers aligned right, load factor cell tinted by level. The aircraft name stands next to its code from 1200px, below that it is a tooltip. The flight number, with a small chart icon, opens the similar flights. Its whole cell is the target.
- **No results:** replaces the table. Names the likely reason and the active filters, offers ± 7 days where that can help, and a reset.
- **Load factor mark:** 9px triangle, up for high and down for low, none for normal.
- **Similar flights drawer:** panel on the right with criteria, window, two deviation cards and a table. Each card has a distribution.
- **Distribution:** gray columns for the similar flights, one accent line with a dot for this flight, and a sentence with its rank. At most 12 bins of a round width.
- **Targets:** at least 24px with a mouse. Slider handles and sort buttons grow to 44px on touch. Slider handles look 18px, the target around them is larger.
- **Skip link:** first tab stop, visible only with focus, jumps to the results.

## Do's and Don'ts

### Do:
- **Do** pair every load factor color with the triangle mark.
- **Do** keep the "Simulated flight-level data" label visible in every state.
- **Do** define colors for light and dark with `light-dark()` or Mantine variables.
- **Do** use Mantine components and theme settings before custom CSS.

### Don't:
- **Don't** use red and green for load factor.
- **Don't** put a click handler on a row without a real button inside it.
- **Don't** hide old results while new ones load, fade them.
