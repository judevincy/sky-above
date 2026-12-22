# Sky Above

A live "planes over my house" radar for Home Assistant. No accounts or API keys.

Based on an original idea and spec by **Jeremy Igoe**. Built with Claude.

![Sky Above radar with map layer, 58 mile range](docs/screenshot.png)

## Features
- Radar and flight list: airline, private, military, police, air ambulance
- Range buttons (7, 14, 29, 58 miles), plus mouse-wheel and pinch zoom (double-click to reset)
- Tap a plane for details and a live map link
- Compass mode (needs HTTPS and a phone with a compass)
- Map layer under the radar (OpenStreetMap data via OpenStreetMap tiles), with a MAP ON/OFF button. Set `map: false` in the card config to disable it; the tile server sees your area to about 1 km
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
If Sky Above is useful to you, you can [buy me a coffee](https://buymeacoffee.com/judev).

[<img src="docs/buymeacoffee.png" alt="Buy me a coffee" width="200">](https://buymeacoffee.com/judev)
