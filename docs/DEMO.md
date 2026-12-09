# RouteCast product demo (7 to 9 minutes)

A walkthrough of the hosted application at https://routecast.duckdns.org.
Weather is the live forecast, so the levels on the day differ from any
recording.

## Before recording

- Find a trip with weather worth showing. Check a wind or snow map for the
  next 48 hours and choose a route that crosses it, for example across the
  Plains on a windy day or through the Rockies in snow. Denver, CO to
  Kansas City, MO is a reliable fallback.
- Open the site once beforehand, so the first request is not a cold start.
- Use a desktop browser window at least 1280 px wide.

## 1. The problem (0:00 to 0:45)

- A truck's risk depends on the weather where it will be, when it gets there,
  not on today's forecast at the depot.
- RouteCast plans up to three truck routes and rates the forecast along each
  one at the truck's arrival time. Load weight is part of the rating. It then
  recommends the safest practical route.

## 2. Plan a trip (0:45 to 2:00)

1. Type the origin and pick a suggestion. Do the same for the destination.
2. Set the departure a few hours ahead, and point out the time zone label on
   the field.
3. Enter a load of 42,000 lb and leave the interval at 50 miles.
4. Plan the trip. Routes appear first; the heatmap follows a moment later.

## 3. The recommendation (2:00 to 3:30)

- Read the recommendation and its one-sentence reason. The reason names the
  step that decided it: No Travel, Severe or High miles, average risk, or
  travel time.
- Show the notices next to the routes they concern, for example "Driving time
  exceeds 11 hours" or "Only 2 distinct routes were found for this trip."
- Walk through one route card: driving time, distance, arrival, the road strip
  coloured by level, and miles at each level.

## 4. Checkpoints on the map (3:30 to 5:00)

- Routes are coloured segment by segment. Each checkpoint owns the road
  nearest to it. The recommended route is drawn heavier.
- Select a checkpoint. It shows the arrival time, sustained wind, gust, rain,
  snow, level and the reason, for example "Severe: gusts 41 mph with 42,000 lb load".
- Show the legend, including grey for Unknown. Unknown weather is never
  counted as Low.

## 5. Load and interval (5:00 to 6:15)

- Change the load to 20,000 lb and plan again. Checkpoints in 35 to 55 mph
  wind drop a level, because the stricter load rules apply only above
  30,000 lb and 40,000 lb.
- Change the interval to 10 miles. Checkpoints are denser and mile totals are
  finer, and the recommendation can change because each checkpoint speaks for
  less road.

## 6. Heatmap and slider (6:15 to 7:45)

- The heatmap shows the same risk levels along a 50-mile corridor around the
  routes.
- Drag the slider from hour 0 (departure) to hour 48. The weather moves and
  the truck markers advance along their routes. All 49 hours were loaded with
  the plan, so dragging makes no requests and stays smooth.
- The slider changes only the view, never the rating or the recommendation.

## 7. Under the hood (7:45 to 8:45)

- Django and DRF on the backend: rating, segments and ranking are pure
  functions, and every threshold is defined in one file.
- React, TypeScript and MapLibre on the frontend. It displays what the server
  returns and computes no risk.
- TomTom truck routing and the Open-Meteo forecast are called from the
  server only, so no key reaches the browser.
- If the weather service fails or its limit is reached, routes still appear,
  weather shows as Unknown with a warning, and the heatmap says it is
  unavailable.
- Future work: mandatory rest stops in arrival times.
