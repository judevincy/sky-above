# Sky Above

A Home Assistant integration (`custom_components/sky_above`) with its own dashboard card.

## Rules
- **Two copies of the card.** `dist/flight-radar-card.js` (version 1 users) and `custom_components/sky_above/www/flight-radar-card.js` must be identical. CI checks this.
- **Version 1 must keep working.** The card also runs with the old package, which has `input_number` helpers and no tracking.
- **Never change unique ids or entity ids.** Dashboards and history depend on them.
- **Never attach files to a release.** Card downloads would switch to them and break.
- **Contrast:** text needs at least 4.5:1 against its background, in every theme and state. Never fade text with opacity. `tests/test_contrast.py` checks this.
- **Motion:** respect `prefers-reduced-motion`. Never use colour alone to show something.
- **Privacy:** only a position rounded to about 1 km may leave the house. Tests use made-up planes and no network.
- **No guesses in the data.** If a route or owner isn't known, say so.
- Escape everything from the feeds with `esc()` before it goes into HTML.

## Checks
`python -m pytest -q` and `node --check dist/flight-radar-card.js`
