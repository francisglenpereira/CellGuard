# F13 — Visual design

Appearance only. No new features; labels, flows, API and calculations stay as they are.

## Problems seen in screenshots of every screen

- Near-white page with no separation between surfaces; the app reads as an unstyled document.
- Result cells put white chips on dark hatching, which looks noisy.
- On a phone the 4×4 result table does not fit.
- Fonts differ by operating system.

## Direction

A printed statistical table lying on a desk. The desk is a cool tinted field with a very faint cell
grid; the work sits on white sheets; a deep petrol band carries the name, the steps and the home
headline. The hatched cell with the red number stays the one memorable element.

| Token | Value | Use |
|---|---|---|
| desk | `#dde6e9` | page background |
| sheet | `#ffffff` | work surfaces |
| petrol | `#113b48` | header, home band, headings |
| ink | `#17272e` | text |
| teal | `#0a6470` | actions and selection |
| leak | `#ab231b` | exposed values only |

Type: Source Serif 4 for headings and arithmetic, Source Sans 3 for everything else (both OFL,
served by the app itself, no outside requests). Text is left-aligned; table figures are
right-aligned and tabular.

Avoided on purpose: gradient washes, identical card grids, all-capital eyebrow labels, decorative
motion, dark mode.

## Checks

`e2e/design.spec.ts`, on every screen at 1280 and 375 px: no sideways page scroll, text contrast at
least 4.5:1, the app's own fonts loaded, a tinted background, no outside requests, no console
errors. All earlier tests must pass unchanged.
