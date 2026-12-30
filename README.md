<div align="center">

# ✈️ Sky Above

[<img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=%E2%98%95&slug=Judev&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a coffee" width="220">](https://buymeacoffee.com/judev)

**A live radar of the planes over your house.**<br>
Airline, private, military and police aircraft on one Home Assistant card. No accounts or API keys.

![Home Assistant](https://img.shields.io/badge/Home%20Assistant-custom%20card-41BDF5?logo=homeassistant&logoColor=white)
![API keys](https://img.shields.io/badge/API%20keys-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

[Features](#features) · [Install](#install) · [Alerts](#5-set-up-phone-alerts) · [Troubleshooting](#troubleshooting) · [Notes](#notes) · [Support](#support)

<img src="docs/screenshot.png" alt="Sky Above radar at 58 miles, with airline, charter, private, air ambulance and notable aircraft" width="760">

Based on an original idea and spec by **Jeremy Igoe**. Built with Claude.

</div>

## Features
- Radar and flight list: airline, charter, private, military, police, air ambulance
- Range buttons (7, 14, 29, 58 miles), plus mouse-wheel and pinch zoom (double-click to reset)
- Tap a plane for details and a live map link
- Compass mode (needs an `https://` address and a phone with a compass; everything else works over a plain local `http://` address)
- Map layer under the radar (OpenStreetMap tiles), with a MAP ON/OFF button. Set `map: false` in the card config to disable it; the tile server sees your area to about 1 km
- Compact phone layout
- Phone alerts for police or military aircraft within an alert distance you set (the radar range must be at least that large)
- **Notable aircraft** from the community [Plane-Alert list](https://github.com/sdr-enthusiasts/plane-alert-db) (about 17,700 aircraft): warbirds, air ambulances, coastguard, display teams and more, with a filter, extra details and an opt-in phone alert
- Opt-in phone alert for emergency-squawk aircraft (7700/7500) within the same alert distance; radio failure (7600) available separately

## Install

Allow about 15 minutes. Steps 1 to 4 give you the radar. Step 5 adds phone alerts.

> **Installed with HACS?** HACS only installs the radar card. You still need to:
> 1. Copy both files in `flight_tracker/` and `packages/overhead_flights.yaml` into your config folder (step 1, skip the card row).
> 2. Switch on packages (step 2) and restart (step 3).
> 3. Add the card to a dashboard (step 4, the HACS install is already done).
>
> Without these files, the card has no data to show.

### Before you start
- Home Assistant with administrator access, and a way to edit files in the config folder (File editor, Studio Code Server or Samba share add-on).
- Your home location set in **Settings > System > General** (the radar is centred on `zone.home`).
- For phone alerts: the Home Assistant app installed and logged in on each phone, with notifications allowed.

### 1. Copy the files
On this page choose **Code > Download ZIP**, unzip it, and copy these four files into your config folder. Create any folder that does not exist.

| File | Goes to | What it does |
|---|---|---|
| `flight_tracker/overhead.py` | `/config/flight_tracker/overhead.py` | Fetches the aircraft |
| `flight_tracker/update_watchlist.py` | `/config/flight_tracker/update_watchlist.py` | Refreshes the Plane-Alert list once a night |
| `packages/overhead_flights.yaml` | `/config/packages/overhead_flights.yaml` | Sensors, range helper and alert automation |
| `dist/flight-radar-card.js` | `/config/www/flight-radar/flight-radar-card.js` | The radar card (skip this row if you install the card with HACS, see step 4) |

### 2. Switch on packages
Add this to `configuration.yaml`. If you have no `homeassistant:` section yet, which is common, add both lines as they are, at the left edge on their own lines. The second line is indented by two spaces (spaces, not Tab). If you already have a `homeassistant:` block, add only the `packages:` line inside it, because only one `homeassistant:` section is allowed. If you already load packages from another folder, put `overhead_flights.yaml` there instead.

```yaml
homeassistant:
  packages: !include_dir_named packages
```

Optional: the sensor holds a lot of data, so you can keep it out of your history database. If you already have a `recorder:` block, merge this into it.

```yaml
recorder:
  exclude:
    entities:
      - sensor.flights_overhead
```

### 3. Check and restart
1. Go to **Settings > Tools > YAML** (**Developer tools > YAML** on older versions) and select **Check configuration**.
2. Restart Home Assistant.
3. In **Tools > States**, find `sensor.flights_overhead`. Its state is the number of aircraft in range and its `error` attribute should be empty.

The alert step (5) can be done now or later. Until you do it, Home Assistant may report that the `notify.mobile_app_YOUR_PHONE` action does not exist.

### 4. Add the card
1. Install the card, either way:
   - **HACS (recommended):** in HACS open the **⋮** menu, choose **Custom repositories**, add `https://github.com/judevincy/sky-above` with type **Dashboard** (called **Lovelace** in older versions), then download **Sky Above**. HACS adds the resource for you. HACS installs only the card, so the files in step 1 (`overhead.py` and the package) still need copying by hand.
   - **Manual:** go to **Settings > Dashboards**, open the **⋮** menu, choose **Resources** and add URL `/local/flight-radar/flight-radar-card.js` with type **JavaScript module**.
2. In **Settings > Dashboards**, add a new dashboard from scratch with the URL `sky-above`.
3. Open it, edit the view, set **View type** to **Panel (single card)** and the view URL to `radar`.
4. Add a **Manual** card:

   ```yaml
   type: custom:flight-radar-card
   entity: sensor.flights_overhead
   ```

5. Refresh the browser. In the phone app, close and reopen it if the card does not appear.
6. **Select the 14 mi range button or larger.** A new install starts at 7 miles.

To show the radar on an existing dashboard instead, add the same card there and see the note about `/sky-above/radar` in step 5.

### 5. Set up phone alerts
**a. Find your phone's notify action.** Go to **Settings > Tools > Actions** and type `notify.mobile_app`. You will see one entry per phone, such as `notify.mobile_app_pixel_8`.

**b. Send a test** from the same screen. If it does not arrive, fix that before going further.

```yaml
action: notify.mobile_app_YOUR_PHONE
data:
  title: Sky Above test
  message: Alerts can reach this phone.
  data:
    ttl: 0
    priority: high
```

**c. Put the name in the package.** In `/config/packages/overhead_flights.yaml`, replace `notify.mobile_app_YOUR_PHONE` with your action. It appears **three times**, in the police/military, emergency and notable aircraft alerts, so change all of them.

**More than one phone?** Create a group in `configuration.yaml`, then use `notify.my_phones` in the package. If you already have a `notify:` block, add the group to it.

```yaml
notify:
  - platform: group
    name: my_phones
    services:
      - action: mobile_app_first_phone
      - action: mobile_app_second_phone
```

**d. Restart Home Assistant**, then check that **Sky Above - police or military aircraft alert** is listed and on under **Settings > Automations & scenes**.

**How alerts behave**
- They fire when a police or military aircraft comes within the **alert distance**. **A new install starts at 1 mile, so set it first** (14 is a good start). Your setting is remembered over restarts. To change it (for example to 1 mile for helicopters you can actually see), set the helper **Sky Above alert distance** (`input_number.sky_above_alert_miles`) in **Settings > Devices & services > Helpers**, or on any dashboard.
- The radar range must be **at least the alert distance**. With an alert distance of 14 miles, a 7 mile radar range means the sensor only holds aircraft about 7 miles out, so alerts only cover that distance.
- At most one alert every 10 minutes.
- **Don't rely on them for safety or security.** Aircraft position data is not authenticated, so anyone transmitting a callsign such as `NPAS99` would show up as police. Don't connect locks, alarms or other automations to these alerts.
- Tapping the alert opens `/sky-above/radar`. If your dashboard has a different URL, change `url` and `clickAction` in the package.
- Running the automation by hand will not send a test, because there is no aircraft to report. Use the test in step b.

**Emergency-squawk alert (opt-in)**
- A separate automation, **Sky Above - emergency aircraft alert**, fires when an aircraft squawking **7700** (general emergency) or **7500** (hijack) comes within the alert distance, or when the feed marks a flight as an emergency.
- **7600** (radio failure) is common enough to be noisy, so it has its own sensor, `binary_sensor.radio_failure_aircraft_overhead`, and is left out of the alert by default. To include it, add that sensor to the automation's trigger list.
- Squawk codes carry no authentication, just like the position data above, so never wire this alert to locks, alarms or anything safety-critical.

**Notable aircraft (Plane-Alert list)**
- The list is refreshed **once a night, between 00:15 and 00:30**, by a separate low-priority script. It is only downloaded if it changed. The radar itself never downloads it, and keeps using the last good copy if an update fails.
- To load it straight away on a new install, run the action `shell_command.sky_above_update_watchlist` once in **Settings > Tools > Actions**.
- Listed aircraft get a ★ label. Click **★ Notable** at the top to show only those.
- For phone alerts, turn on `input_boolean.sky_above_notable_alerts`. It is off by default. It uses the same alert distance.
- Alerts cover Historic, Flying Doctors (air ambulance), Aerobatic Teams, Coastguard and Royal Aircraft. To change that, edit the category list in the package. Names must match [the list's categories](https://github.com/sdr-enthusiasts/plane-alert-db) exactly.
- The list is made by volunteers and can be wrong or out of date.

**Android phones that miss alerts:** set the Home Assistant app to unrestricted battery use and turn off "sleeping apps" for it.

## Using the card
| Feature | How |
|---|---|
| Range | 7, 14, 29 and 58 mile buttons. The last one you picked is remembered per browser |
| Filter | Click **Airline**, **Private**, **Military** or **Police** at the top to show only that type on the radar and in the list. Click it again, or **In the sky**, to show everything. Remembered per browser |
| Charter / other | Company jets, charters and flying schools that use airline-style callsigns. They fly somewhere different each time, so free sources have no route for them and the card says "No public route". Private planes flying under their registration get the same wording |
| Zoom | Mouse wheel or pinch. Double-click to reset |
| Aircraft details | Tap a plane or a list entry, then **Live map** for its track |
| Alert distance | **ALERT − / +** in the card header sets `input_number.sky_above_alert_miles`. A dashed pink ring on the radar shows the distance. Needs the package from this repo, because the card only shows the control when that helper exists |
| Map layer | **MAP ON/OFF** button, remembered per browser |
| Compass mode | **COMPASS** button. Needs an `https://` address (Nabu Casa, a Cloudflare tunnel, DuckDNS and similar all work) and a phone with a compass. On a local `http://` address the radar works but the button explains that it needs https. Tested on Android over https |

Card options:

```yaml
type: custom:flight-radar-card
entity: sensor.flights_overhead   # required
title: SKY ABOVE                  # optional heading
map: false                        # optional, removes the map and its button
```

## Troubleshooting
| Problem | Check |
|---|---|
| `Custom element doesn't exist: flight-radar-card` | The resource URL and type in step 4, then refresh the browser |
| `Entity sensor.flights_overhead not found` | Packages are switched on (step 2) and you restarted |
| `No live data` | Home Assistant can reach `opendata.adsb.fi` and `api.adsb.lol` |
| `Route not known` on most airline flights | Home Assistant can reach `vrs-standing-data.adsb.lol` and `api.adsbdb.com`. Charter, training, helicopter and private flights usually have no route |
| No range buttons | `input_number.sky_above_radius` exists. It comes from the package |
| No aircraft | Select a larger range, and check your home location |
| No alerts | The phone test in step 5b works, the automation is on, and the radar range is at least the alert distance, which is 1 mile on a new install |

## Sharing screenshots
The radar is centred on your home. A zoomed-in screenshot, especially with the map layer on, can show where you live. Use a wide range (58 miles), or turn the map off, before you share one.

## Updating
If you installed the card with HACS, update it from HACS. Copy the other new files over the old ones. Re-apply your notify action if you replaced the package file. Restart. For a manual card install, change the resource URL to `/local/flight-radar/flight-radar-card.js?v=2` (raise the number each time) so browsers load the new card.

## Removing
Delete the dashboard and the resource, delete the four files (and `cache.json`, `last.json` and `watchlist.db` in `/config/flight_tracker`), then restart. Remove the recorder and notify lines if you added them.

## Alert example
<img src="docs/alert-s24.jpg" alt="Phone notification: Police helicopter overhead, UKP41, 13.9 miles away" width="400"> <img src="docs/alert-military-s24.jpg" alt="Phone notification: Military aircraft overhead, IRL283 Irish Air Corps, 13.1 miles away" width="400">

Left: a police helicopter alert (22 Dec 2026). Right: a military aircraft alert (23 Dec 2026).

## Notes
- Home position is read from `zone.home` and rounded to about 1 km before it is sent to the flight feeds.
- **Police alerts are confirmed working.** On 22 Dec 2026 a real police helicopter (NPAS UKP41) triggered the alert and it showed up on an Android phone, as in the pictures under "Alert example". Please report what you see. Military alerts work too: on 23 Dec 2026 an Irish Air Corps Pilatus PC-12 (IRL283) triggered one.
- Alerts are sent at high priority so Android phones show them at once.
- The card loads its fonts from Google Fonts.
- Police aircraft on the Plane-Alert list are recognised in any country. For the rest, detection uses UK patterns. For other countries, edit the `classify` function in `/config/flight_tracker/overhead.py`. This line marks an aircraft as police if its registration starts with `G-POL`, its callsign starts with `UKP` or `NPAS`, or its owner name contains "police":

  ```python
  if reg.startswith("G-POL") or call.startswith(("UKP", "NPAS")) or "police" in low:
  ```

  Tap a police helicopter in the radar list to see its registration, callsign and owner, then add what you see (for example another callsign prefix inside the brackets, or another word to match in the owner name). No restart is needed, because the script runs again on every refresh. The ambulance rule on the next line works the same way. Military detection uses a flag in the data and is not country specific.
- Data: [adsb.fi](https://adsb.fi) (personal, non-commercial use), adsb.lol, adsbdb.com. Check their terms. Routes come from [Virtual Radar Server's standing data](https://github.com/vradarserver/standing-data) (CC0), served by adsb.lol, with adsbdb.com as the fallback. Notable aircraft come from [Plane-Alert](https://github.com/sdr-enthusiasts/plane-alert-db) by SDR-Enthusiasts and contributors, under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Your Home Assistant downloads it directly, and it is not included in this repository.

## Support
Sky Above is free. If it is useful to you, you can [buy me a coffee](https://buymeacoffee.com/judev).
