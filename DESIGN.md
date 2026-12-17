---
name: PaxScope
description: Passenger figures and load factor per flight
colors:
  accent: "#0b7285"
  accent-dark: "#3bc9db"
  load-high: "#1971c2"
  load-high-dark: "#338ced"
  load-low: "#d9480f"
  load-low-dark: "#e76624"
  surface: "#ffffff"
  surface-dark: "#242424"
  text-muted: "#5c656e"
  text-muted-dark: "#a6a6a6"
  field-border: "#ced4da"
  field-border-dark: "#424242"
typography:
  headline:
    fontFamily: "-apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif"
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

A quiet working tool on the default Mantine 9 look: white or dark gray surfaces, thin borders, one cyan accent. Color is kept for load factor, the one value that needs judging. Light and dark follow the system setting.

## Colors

- **Accent** (cyan 9, dark: cyan 6): links, sliders, the active page. Dark mode links use the lighter #3bc9db.
- **High load factor** (#1971c2, dark #338ced): mark, with a 14% tint on the load factor cell (dark 24%).
- **Low load factor** (#d9480f, dark #e76624): mark, with a 16% tint on the load factor cell (dark 26%).
- **Muted text** (#5c656e, dark #a6a6a6): labels, notes and hints.

**The Two Signals Rule.** Blue and orange in the table mean load factor and nothing else. The orange "Simulated" badge in the header is the one exception today.

**The Readable Gray Rule.** All text, placeholders included, has at least 4.5:1 contrast in both themes. The Mantine defaults do not, so `AppProviders.tsx` overrides them.

## Typography

The system font at all sizes. Numbers in tables use `tabular-nums`. Big figures are 28px, 22px on phones.

## Layout

One centered column (Mantine container `xl`, 1288px of content) with 16px gaps, in this order: header, filters, summary, legend and export, table, paging. Filters use 4 columns, 2 on small screens and 1 on phones. The table shows 12 columns from 768px and scrolls sideways where 960px do not fit. Phones get 4 columns (flight with route, date, total, load factor) and never scroll sideways.

## Elevation & Depth

Flat. Panels are separated by a 1px border. Only popovers, dropdowns and the drawer have a shadow.

## Shapes

Panels use the Mantine `md` radius, controls the default radius, legend swatches `sm`.

## Components

- **Filter panel:** bordered panel with 7 fields, 2 range sliders and Reset. On phones it starts closed, and its button names the active filters. Sliders search on release, the flight number 400 ms after typing.
- **Summary card:** muted label, big figure, muted note. Old values fade to 55% while new ones load.
- **Flight table:** sort button in every header, sticky header, row hover, numbers aligned right, load factor cell tinted by level. The flight number, with a small chart icon, opens the similar flights. Its whole cell is the target.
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
