<div align="center">

# ✈️ Sky Above

[<img src="docs/buymeacoffee.png" alt="Buy me a coffee" width="220">](https://buymeacoffee.com/judev)

**A live radar of the planes over your house.**<br>
Airline, private, military and police aircraft on one Home Assistant card. No accounts or API keys.

![Home Assistant](https://img.shields.io/badge/Home%20Assistant-custom%20card-41BDF5?logo=homeassistant&logoColor=white)
![API keys](https://img.shields.io/badge/API%20keys-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

[Features](#features) · [Install](#install) · [Notes](#notes) · [Support](#support)

<img src="docs/screenshot.png" alt="Sky Above radar with map layer, 58 mile range" width="760">

Based on an original idea and spec by **Jeremy Igoe**. Built with Claude.

</div>

## Features
- Radar and flight list: airline, private, military, police, air ambulance
- Range buttons (7, 14, 29, 58 miles), plus mouse-wheel and pinch zoom (double-click to reset)
- Tap a plane for details and a live map link
- Compass mode (needs HTTPS and a phone with a compass)
- Map layer under the radar (OpenStreetMap tiles), with a MAP ON/OFF button. Set `map: false` in the card config to disable it; the tile server sees your area to about 1 km
- Compact phone layout
- Phone alerts for police or military aircraft within 14 miles

## Install
1. Copy the folders into your Home Assistant config folder:
   - `flight_tracker/overhead.py`
   - `packages/overhead_flights.yaml`
   - `www/flight-radar/flight-radar-card.js`
2. Switch on packages in `configuration.yaml` (add to your existing `homeassistant:` block if you have one):

   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```

3. In the package file, change `notify.mobile_app_YOUR_PHONE` to your own notify action.
4. Optional: exclude `sensor.flights_overhead` from the recorder, as its attributes are large.
5. Check the configuration, then restart Home Assistant.
6. Add a dashboard resource: `/local/flight-radar/flight-radar-card.js`, type **JavaScript module**.
7. Create a dashboard with URL `sky-above`, a panel view with path `radar`, and this card:

   ```yaml
   type: custom:flight-radar-card
   entity: sensor.flights_overhead
   ```

## Notes
- Home position is read from `zone.home` and rounded to about 1 km before it is sent to the flight feeds.
- **Police alerts are confirmed working.** On 22 Dec 2026 the automation triggered on a real police helicopter, and a test notification reached an iPhone SE through the Home Assistant app. Please report what you see.
- Alerts are sent at high priority so Android phones show them at once. If an Android phone still misses them, set the Home Assistant app to unrestricted battery use and turn off "sleeping apps" for it.
- Police detection uses UK patterns. Edit `overhead.py` for other countries.
- Data: [adsb.fi](https://adsb.fi) (personal, non-commercial use), adsb.lol, adsbdb.com. Check their terms.

## Support
Sky Above is free. If it is useful to you, you can [buy me a coffee](https://buymeacoffee.com/judev).
