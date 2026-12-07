---
name: map-ui
description: Visual and performance rules for the map, route cards, heatmap and slider of the truck routing app. Use for any frontend work on the map screen.
---

The map screen is the product. Smoothness and clarity matter more than decoration.

## Design direction

Who and what: a driver or dispatcher deciding, before departure, which route
to take and whether to leave at all. The screen answers "which route, and is
it safe to go now?" in one glance, then lets them check why.

Vernacular: highway signage, mile markers, the road itself. The interface is
quiet concrete and asphalt; colour is reserved for risk, and blue for "you
selected this". The one memorable element is the **road strip**.

### Tokens (define once in `theme/tokens.css`)

| Token | Hex | Use |
|---|---|---|
| `--asphalt` | `#1f262b` | Text, route casings, marker rings, the road strip bar |
| `--concrete` | `#f1f2f0` | Panel and page surface |
| `--shoulder` | `#d5d9db` | Dividers, input borders, slider track |
| `--paper` | `#ffffff` | Inputs, popover, the selected card |
| `--interstate` | `#1f4e99` | Selection, focus ring, primary button, slider thumb |
| `--muted-ink` | `#5b6670` | Secondary text (meets 4.5:1 on concrete) |

Risk levels (validated with the dataviz script: adjacent pairs pass the
colour-blind and normal-vision checks; ordered light to dark):

| Level | Fill | Text on fill | Secondary cue |
|---|---|---|---|
| Low | `#80ddbd` | asphalt | label "Low" |
| Moderate | `#cfa508` | asphalt | label "Moderate" |
| High | `#dc6100` | asphalt | label "High" |
| Severe | `#b71532` | white | label "Severe" |
| No travel | `#52134f` | white | label "No travel", marker with a bar through it |
| Unknown | `#8a9099` | asphalt | label "Unknown", dashed line, hatched cell |

Low is lighter than the pale base map, so every risk-coloured mark carries an
asphalt casing (lines) or a 2 px asphalt ring (markers, strip lanes). Never
show risk by colour alone: cards, legend, popover and list all print the label.

### Type

- One family: **Overpass** (open-source, drawn from the US highway sign
  alphabet), self-hosted via `@fontsource/overpass`, weights 400, 600, 800.
- Numbers use tabular figures (`font-variant-numeric: tabular-nums`) so mile
  and time columns align.
- Scale (1.25): 13 / 15 / 18 / 23 / 29 px. Body 15/22. Sentence case
  everywhere; no all-caps labels, no eyebrow text.
- Left-aligned throughout. Numbers right-aligned in the checkpoint list.

### Layout

Desktop (900 px and wider):

```
┌──────────────┬───────────────────────────────────────────┐
│ RouteCast    │                                   legend  │
│              │                                           │
│ Trip form    │                 map                       │
│ (collapses   │        routes, checkpoints,               │
│  to summary) │        heatmap, trucks                    │
│              │                                           │
│ Recommend-   │                                           │
│ ation + why  │                                           │
│ Notices      │   ┌───────────────────────────────────┐   │
│ Route cards  │   │ Hour 0 ───────●─────────── 48     │   │
│ (road strip) │   │ Tue 14:00 CET   "+9 h, Tue 23:00" │   │
│ Checkpoints  │   └───────────────────────────────────┘   │
└──────────────┴───────────────────────────────────────────┘
   400 px fixed       fills the rest; slider floats bottom
```

Narrow screens: map on top, panel becomes a bottom sheet with three heights
(peek: recommendation only; half: cards; full: checkpoint list). The slider
sits just above the sheet.

### Panel order and states

1. **Empty**: the form, with the line "Plan a truck route and see the
   weather it will drive through." Map shows the continental US.
2. **Form**: Origin, Destination (suggestions while typing), Departure (with
   time zone label), Load (lb), Checkpoint every 10 / 25 / 50 miles
   (segmented control), button "Find routes".
3. **Loading**: button reads "Finding routes…"; cards area shows three
   skeleton road strips. The map does not dim.
4. **Results**: form collapses to a two-line summary ("Denver, CO to Kansas
   City, MO" / "Tue 8 Dec, 14:00 CET, 42,000 lb") with "Edit trip".
   - Recommendation block: "Take Route B" in 23 px 800 weight, the reason
     sentence under it. In "do not depart" status the block reads "Don't depart
     at this time" with the least-bad route named, on a No travel tint.
   - Notices: information notices in concrete with an "i" glyph; warnings
     with an amber left bar and a warning glyph; demo weather notice pinned.
   - Route cards in rank order. Each card: route letter in a sign-shaped badge,
     rank, duration, distance, arrival time, the road strip, miles by level as
     a short labelled list, unknown-miles warning if any, route notices.
     Selected card: paper background and a 3 px interstate left edge.
   - Checkpoint list for the selected route: mile, ETA, wind (sustained /
     gust, rated value in bold), rain, snow, level label. This is also the
     accessible table view of the map.
5. **Error**: the message from the API in plain words with what to change,
   field errors shown under their fields; nothing else is cleared.

### The road strip (the signature element)

A horizontal bar drawn like a road seen from above: asphalt bar 14 px tall,
the risk colour as the lane running along its centre, split exactly at the
segments' `from_mile`/`to_mile`, with 2 px asphalt gaps between levels. Small
white mile-marker ticks at each checkpoint. A truck glyph sits at the slider
hour's position (from the backend's per-hour truck miles), moving with the
slider. All three strips share one mile scale so route lengths compare
honestly. Hovering or focusing a stretch shows that checkpoint's level and
reason; clicking it selects the checkpoint on the map.

### Map styling

- OpenFreeMap "positron"-style light base, further desaturated so risk owns
  the colour. Labels stay above the heatmap, below the routes.
- Routes: 7 px asphalt casing under a 4 px risk line; the recommended route
  9 px / 6 px and drawn on top; non-selected routes at 60% opacity, never
  hidden. Unknown segments dashed.
- Checkpoints: 10 px circles in the risk colour with a 2 px asphalt ring; the
  selected one 14 px with an interstate ring. Hit area 24 px.
- Heatmap cells: risk colour at 35% opacity, Low at 12%, Unknown as a light
  hatch. Cells have no outlines.
- Trucks: a small asphalt chevron pointing along the route, route letter beside it.
- Checkpoint popover: paper card anchored to the marker; ETA first, then
  wind sustained / gust (rated one marked), rain, snow, level label and reason.

### Motion

One orchestrated moment: when results arrive, the map fits the routes and
the recommended route's line draws once (300 ms). Everything else responds
to the user only: card selection fits the route (250 ms ease), the sheet
snaps. `prefers-reduced-motion` turns all of it into instant changes. The
slider never animates; it follows the pointer frame by frame.

### Copy

Plain verbs, sentence case, no filler. Button names match outcomes ("Find
routes" → results; "Edit trip" → form). Errors say what happened and what to
change ("Departure is in the past. Choose a time from now on."). Units are
always printed: "mph", "in/h", "mi", "lb".

### Quality floor

Keyboard: every control reachable, visible 2 px interstate focus ring, the
slider moves by 1 h with arrows and 6 h with Page Up/Down, cards and strip
stretches are focusable. Contrast: text 4.5:1 on its surface. Works from
360 px wide.

## Layout

- Map fills the screen. Trip form and route cards sit in one side panel
  (bottom sheet on narrow screens). Slider sits along the bottom of the map.
- One primary action: "Find routes". Results replace the empty state in place.
- The recommendation and its one-sentence reason are the first thing in the
  results, above the cards.

## Colour

- One colour per level, used identically for segments, checkpoints, cards,
  heatmap and legend. Define them once in a single theme file.
- Low to No Travel must stay distinguishable for colour-blind users: vary
  lightness as well as hue, and always pair colour with a text label.
- Unknown is neutral grey with a dashed line, never a "safe" colour.
- The heatmap is semi-transparent so roads and labels stay readable; routes
  draw above it.

## Routes and checkpoints

- The recommended route is thicker and on top; others are thinner, not hidden.
- Selecting a card or a route focuses it and fits it in view.
- Checkpoint details show ETA, sustained wind, gust, rain, snow, level and
  reason with units. Mark which wind value was rated.
- Notices sit with the recommendation; a route's notice also appears on its card.
- The map attribution includes "Routes © TomTom" and "Weather data by
  Open-Meteo.com" (linked), next to the OpenFreeMap and OpenStreetMap credits.
- The demo weather notice stays visible whenever results are shown, so demo
  data can never be mistaken for a forecast. Warnings look different from
  information notices.
- The departure field shows the browser's time zone label.
- Format: miles to whole numbers, durations as "8 h 40 min", times with zone label.

## Performance rules

- All 49 heatmap hours arrive in one response. Changing the slider only swaps
  which hour's values the existing layer shows. No network request, no layer
  teardown, no React re-render of the map.
- Update map data through the map library's own data-update calls; do not
  recreate sources or layers on change.
- Simplify route geometry for drawing if it is very long; keep full geometry
  for calculations on the backend.
- Debounce address suggestions. Cancel stale requests.
- Every request has a loading state and a readable error state.
- An unavailable heatmap is a quiet message on the map, not an error; the
  slider still moves the trucks.

## Checking the work

Run the app and look at it. Provide a screenshot for each state: empty,
loading, results, checkpoint selected, slider at two hours, notices,
heatmap unavailable, error.
