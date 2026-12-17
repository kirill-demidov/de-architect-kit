---
name: de-dashboard-ui
description: Shared interface contract for data dashboards — language and theme switches, signed-in user and logout, page states, number formats and chart tooltips, with ready CSS and JS. Triggers — building or changing any dashboard or report page, a broken light theme, an inconsistent switch or missing user name, or chart hover behaviour.
---

# de-dashboard-ui

One look for every report. The code is in `assets/`: `chrome.css`, `chrome.js`, `chart-tooltip.js`. On the portal the
host serves these files from `/assets/`; a standalone page copies them.

## 1. The control cluster

Top right, in this order: user e-mail · languages · theme · Log out.

- The e-mail and the logout address come from `GET /api/me`. Never write them into the page. The e-mail stays hidden
  until it is known.
- Choices are stored in `localStorage` and restored.
- Do not invent a variant for one report.

Page skeleton:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Net revenue</title>
  <link rel="icon" href="data:,">
  <link rel="stylesheet" href="/assets/chrome.css">
</head>
<body>
  <div id="de-chrome"></div>
  <main>
    <h1 data-en="Net revenue" data-ru="Чистая выручка"></h1>
  </main>
  <script src="/assets/chrome.js"></script>
  <script>
    let rows = null;
    function render() { if (rows === null) return; /* draw */ }
    DEChrome.init({ languages: ['en', 'ru'], onLanguage: render, onTheme: render });
  </script>
</body>
</html>
```

Call `DEChrome.init` **after** the page's own variables are declared: it calls `render` at once.

One interface language → `languages: ['en']`, and the switch is not shown. The list comes from the profile.

## 2. Languages

- Static text carries every language: `data-en="Version" data-ru="Версия"`. The script fills in the text.
- Text built in code: `DEChrome.t({ en: 'All countries', ru: 'Все страны' })`.
- `data-*` text is inserted as plain text, not as HTML.

## 3. Themes

- Colors come only from CSS variables: `var(--bg)`, `var(--panel)`, `var(--txt)`, `var(--mut)`, `var(--line)`,
  `var(--accent)`, `var(--link)`, `var(--ok)`, `var(--warn)`, `var(--bad)`.
- An active element sets **both** background and text color. White text alone disappears in the light theme. This is the
  most common light-theme bug.
- A new color is defined for both themes.
- Color is never the only signal: add a sign, a label or a shape.

## 4. Page content

- **The first screen answers the question** from the spec: the main number, its change, its period.
- Every number has a unit. Every ratio says what is divided by what.
- The page shows the period, the time zone and "data as of".
- Four states: loading, data, empty ("no orders for this filter"), error ("source unavailable", not a blank page).
- Unknown is a dash, not zero. An incomplete day is marked, or not shown.
- Bar axes start at zero. Two different units do not share one axis.
- Long tables have sorting and an explicit total. A cut list says how many rows are hidden.
- Filters are in the address, so a link reproduces the view. Sensitive values are the exception.
- A definition of each metric is one click away.

## 5. Chart tooltips

Every line and scatter chart shows a tooltip in the page's style. Do not use the native SVG `<title>`: it ignores the
theme and appears late.

- **Lines:** a crosshair that snaps to the nearest date and lists every series at that date. Use
  `attachCrosshair(...)` from `assets/chart-tooltip.js`.
- **Scatter:** an invisible circle of at least 11 px over each point.

```html
<div class="chart-wrap"><svg id="c" viewBox="0 0 800 300"></svg><div class="chart-tip"></div></div>
```

```js
attachCrosshair(wrap, svg, tip, {
  dates,                                  // ['2026-01-01', ...]
  series,                                 // [{ label, color, pts: [1, 2, null] }]
  X: i => ..., Y: v => ...,               // the scales that drew the lines
  fmt: v => v.toLocaleString(),
  plot: { x: 40, y: 10, w: 740, h: 250 }
});
```

A ready-made chart library is fine too. Then it must read the same CSS variables and redraw on `onTheme`.

## 6. Check

- [ ] Both themes, every language
- [ ] Width of a phone and of a wide screen
- [ ] Empty and error states
- [ ] Keyboard focus is visible on controls
- [ ] No errors in the browser console
