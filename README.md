<div align="center">
<center>

# ✈️ Sky Above

[<img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=%E2%98%95&slug=Judev&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a coffee" width="220">](https://buymeacoffee.com/judev)

**A live radar of the planes over your house.**<br>
Airline, private, military and police aircraft on one Home Assistant card.<br>
No accounts, no API keys, no YAML.

![Home Assistant](https://img.shields.io/badge/Home%20Assistant-integration-41BDF5?logo=homeassistant&logoColor=white)
![API keys](https://img.shields.io/badge/API%20keys-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

[Features](#features) · **[New users](#new-users-install)** · **[Moving from version 1](#moving-from-version-1)** · [Tracking](#track-a-plane-or-a-flight-number) · [Own receiver](#your-own-ads-b-receiver) · [Alerts](#alerts) · [Troubleshooting](#troubleshooting) · [Notes](#notes) · [Support](#support)

<img src="docs/screenshot.webp" alt="Sky Above radar at 58 miles with airport markers and the list of planes" width="760">

**Tap a plane** to see its details.

<img src="docs/details.webp" alt="Details window for a Loganair flight in the middle of the radar" width="760">

Based on an original idea and spec by **[Jeremy Igoe](https://www.facebook.com/jezigoe)**. Built with Claude.

</center>
</div>

> **Which part do you need?**
> - **Never used Sky Above?** Go to [New users](#new-users-install).
> - **Already have the radar card?** Go to [Moving from version 1](#moving-from-version-1). Pressing **Update** only updates
>   the card, so there is one change to make by hand, once.

## Features
- Radar and flight list: airline, charter, private, military, police, air ambulance
- **Works with or without your own ADS-B receiver.** Online data by default; add your receiver and it is used first
- **Track a plane or a flight number** and get an alert when it shows up again, on the ground too with your own receiver
- **Settings button** on the radar for alerts, phones and your receiver (admins only)
- **All / My receiver / Online** filter with a count for each, when you have your own receiver
- Phone alerts for police and military aircraft, emergencies (squawk 7700 and 7500) and notable aircraft
- **Notable aircraft** from the community [Plane-Alert list](https://github.com/sdr-enthusiasts/plane-alert-db) (about 17,700): warbirds, air ambulances, coastguard, display teams and more
- Tap a plane for its photo, route and details, or open it on Flightradar24
- Airport markers, an optional rain layer, and each plane's squawk in the list
- With your own receiver: **positions every second**, planes on the ground, and wind and temperature where a plane sends them
- Range buttons (7, 14, 29, 58 miles), zoom, map layer and compass mode
- Nine colour themes, all checked for readable text, one of them colour-blind safe
- Everything is set up on screen. There are no files to copy

## New users: install

Tested on Home Assistant 2026.10 and 2026.12.

1. **Add this repository.** Use this link, which opens your own Home Assistant:

   [![Open in Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=judevincy&repository=sky-above&category=integration)

   Or by hand: open **Settings > Marketplace** (**HACS** on older versions), then **Custom repositories**, and add
   `https://github.com/judevincy/sky-above` with type **Integration**.
2. **Download Sky Above.** If Home Assistant asks for a restart, do that now.
3. **Set it up.** Go to **Settings > Devices & services > Add integration** and choose **Sky Above**. Pick the phones to
   alert, the kinds of alert and the alert distance.
4. **Refresh your browser**, so it loads the card.
5. **Add the radar.** Create a new dashboard with the URL `sky-above`, set the view type to **Panel (single card)** and the
   view URL to `radar`, then add the **Sky Above** card. With this address, tapping an alert opens the radar.
6. **Test it.** On the Sky Above device page, press **Sky Above test alert**. It should reach your phone.

Your home position comes from **Settings > System > General**. You need the Home Assistant app on each phone, with
notifications allowed. To put the radar on another dashboard, add the same card there and change the page an alert opens
under **Sky Above > Configure**.

## Moving from version 1

**Why this is needed:** version 1 was added as a *dashboard card*, and version 2 is an *integration*. Home Assistant keeps
the type you chose when you added the repository, and an update cannot change it. So you add it again once, as an
integration. After that, one **Update** button covers everything.

**What happens to your setup**

| | |
|---|---|
| Phones, alerts, distances | Copied for you |
| Sensor names, history, dashboard | Stay the same |
| Your old files | Kept. One is renamed, none are deleted |
| Alerts while you switch | Keep working until the last restart |
| Radar card while you switch | Missing for a few minutes, between steps 2 and 5 |

**Steps** (about 10 minutes)

1. **Make a backup** of Home Assistant.
2. **Remove the old card.** In **Settings > Marketplace** (**HACS** on older versions), open **Sky Above** and choose
   **Uninstall** (**Remove** in HACS). Leave the files in `flight_tracker` and `packages` where they are.
3. **Also remove the repository from the list. Uninstalling is not enough.** Open the **⋮** menu, choose **Custom
   repositories** and remove `judevincy/sky-above`. If you skip this, Sky Above comes back as a card again.
4. **Add it again with type Integration** and download it: steps 1 and 2 of [New users](#new-users-install). Check the type
   before you add it. **Dashboard** gives you only the card.
5. **Add the integration.** Go to **Settings > Devices & services > Add integration > Sky Above**. The title should say
   **Switch from the older Sky Above**, with your settings filled in. Leave **Turn off the older version for me** on and
   submit.
6. **Restart.** Go to **Settings > Repairs**, open the Sky Above item and submit.
7. **Refresh your browser** and any wall tablets.

If you installed the card by hand instead of with HACS, skip steps 2 and 3, and delete the old entry under
**Settings > Dashboards > Resources** when you have finished.

**Check these if you changed version 1 yourself**
- **Other things in `packages/overhead_flights.yaml`, or a different file name:** Sky Above leaves the file alone and asks you
  to take its part out.
- **Your own automations or cards** that use `input_number.sky_above_alert_miles` or
  `input_boolean.sky_above_notable_alerts` need `number.sky_above_alert_miles` and `switch.sky_above_notable_alerts`.
- **Changes to the alert automations or to `overhead.py`,** such as police callsigns for your country, are not copied.

**To go back:** delete the Sky Above integration, rename `packages/overhead_flights.yaml.disabled` to
`overhead_flights.yaml`, uninstall version 2, add the repository again as **Dashboard**, and restart.

**Not ready to move?** Version 1 keeps working, and its [guide is here](docs/version-1.md).

## Track a plane or a flight number

Tap a plane on the radar to get an alert the next time it shows up. There are two buttons, because they follow
different things:

| Button | What it follows | Good for |
|---|---|---|
| **Track this plane (G-EZBH)** | That exact plane, whatever flight it does | Private jets, warbirds, special paint jobs |
| **Track this flight number (EZY64TP)** | That callsign, whichever plane flies it | A regular service, such as one a friend takes |

- **You only need one.** If you pick both and they match the same plane, you still get a single alert.
- **When it alerts:** when it shows up after at least 10 minutes away. That is anywhere in the range you have
  selected, not only inside the alert distance. A smaller range means a smaller area is watched.
- **On the ground:** with your own receiver, you hear as soon as it starts transmitting, even while parked or taxiing,
  such as at a nearby airport. Your receiver has to be able to pick it up there, and the airport has to be in range.
- **Small private planes** usually show only the plane button, because their callsign is their registration.
- **Airlines can change callsigns** from day to day, so a flight number may not return. The plane button is surer.
- **To see only what you track:** tap **Tracked** at the top. **1/3** means one of your three is in range now.
- **To stop:** tap **Tracked**, then **Manage tracked**, and tap the one to remove. Or tap the plane and press the same
  button again.

You can track up to 50. The list is remembered over restarts. Alerts go to the phones you picked at setup.

Automations can use the `sky_above.track` and `sky_above.untrack` actions.

## Alerts
- **When:** an aircraft comes inside the alert distance. The radar range must be at least as large.
- **How often:** at most one alert of each kind every 10 minutes. Nothing is sent for aircraft already there at startup.
- **Turn kinds on or off** with the switches on the Sky Above device page.
- **Phones and notable categories:** **Settings > Devices & services > Sky Above > Configure**.
- **Police or air ambulance not recognised?** Add it under **Configure**, in **Extra police callsigns** or **Extra air
  ambulance callsigns**. Type the start of its callsign, such as `UKP`, or its full registration, such as `G-ABCD`, with
  commas between them.
- **Radio failure (7600)** is common, so it only has a sensor: `binary_sensor.radio_failure_aircraft_overhead`.
- **Android phones that miss alerts:** give the Home Assistant app unrestricted battery use.
- **Don't rely on them for safety or security.** Aircraft data is not authenticated, so anyone can send a false callsign.
  Never connect locks or alarms to it.

<img src="docs/alert-s24.webp" alt="Phone notification: Police helicopter overhead" width="380"> <img src="docs/alert-military-s24.webp" alt="Phone notification: Military aircraft overhead" width="380">

## Your own ADS-B receiver

Optional. Without one, Sky Above uses online data and there is nothing to do.

With one, open **Settings > Devices & services > Sky Above > Configure** and type its address:

<img src="docs/receiver-setup.webp" alt="The Sky Above settings box for your ADS-B receiver address" width="578">

| Your software | Address to type |
|---|---|
| ultrafeeder, tar1090 in Docker | `192.168.1.50:8080` (use your own address and port) |
| PiAware (SkyAware) | `192.168.1.50/skyaware` |
| tar1090 installed beside readsb or dump1090-fa | `192.168.1.50/tar1090` |

Sky Above adds `/data/aircraft.json` for you. A full address ending in `.json` is used as it is.

- **Your receiver comes first.** Its position, height and speed replace the online ones for every aircraft it hears.
- **Online data fills the gaps:** aircraft your antenna cannot hear, plus registration, owner and route.
- **Live positions:** while the radar is open, planes your receiver hears move every second. Online-only planes, and
  the sensor in Home Assistant, still update every 20 seconds, so your history does not grow.
- **LIVE or ONLINE** beside each plane says whether your receiver hears it. Both are written out, not only coloured.
- **On the ground:** an **On ground** button lists what your receiver hears on an airfield, including ground vehicles
  and airport transmitters. They are not counted as in the sky and never alert. A parked plane sends its position
  rarely, so the last one is kept for up to 10 minutes and its age is shown. Without a position it is listed but not
  drawn. How much you hear on the ground depends on what stands between your antenna and the airport.
- **More details** when you tap a plane: climb rate, autopilot height, airspeed, Mach, wind, outside temperature, ADS-B
  or MLAT, signal strength and when it was last heard. A plane does not send all of these, so only what it sends is shown.
- **Wider ranges:** 115 and 173 mile buttons appear. The list holds the nearest 50 aircraft and everything your receiver hears.
- **If the receiver stops answering,** Sky Above carries on with online data and the card says so.
- **If the internet feeds are down,** you still see what your receiver hears.
- It needs the `aircraft.json` of readsb or a current dump1090-fa. Other formats, such as the FR24 feeder's own page,
  do not work.

## Using the card
| Feature | How |
|---|---|
| Range | 7, 14, 29 and 58 mile buttons, plus 115 and 173 miles with [your own receiver](#your-own-ads-b-receiver). The last one you picked is remembered per browser |
| Filters | Click a type at the top, such as **Private**, to show only that. Click more to add them, so **Private** and **Police** shows both. Click one again to drop it, or **In the sky** to show everything. Remembered per browser |
| Charter / other | Company jets, charters and flying schools that use airline-style callsigns. They fly somewhere different each time, so free sources have no route for them and the card says "No public route". Private planes flying under their registration get the same wording |
| Airports | A control tower marks each one, at ranges up to 58 miles. Tap one for its name, codes, distance and, with your own receiver, the planes on the ground there. Small airfields are marked at 29 miles or closer. The list is from [OurAirports](https://ourairports.com) (public domain) and comes with Sky Above |
| Rain | **RAIN ON/OFF** button, off until you choose it, remembered per browser. Recent rain radar from [RainViewer](https://www.rainviewer.com/), whose free service is for personal and educational use only |
| Zoom | Mouse wheel or pinch. Double-click to reset |
| Aircraft details | Tap a plane or a list entry to open its details in the middle of the screen, track it, or open it on the **Live map** or **Flightradar24**. In the Home Assistant app on Android, Flightradar24 opens in Chrome |
| Themes | **THEME** button: Neon, Tokyo Night, Catppuccin, Dracula, Radar green, Amber, Night, Day, Colour-blind safe, or **Auto** to follow Home Assistant's light and dark mode. Remembered per browser |
| Screen size | The radar and its buttons always fit the window, and the list scrolls. On a phone the list is below the radar. If two plane names would overlap, one is hidden until you tap that plane or zoom in |
| Alert distance | **ALERT − / +** at the top sets how close an aircraft must come before you get an alert. A dashed pink ring shows it on the radar |
| Map layer | **MAP ON/OFF** button, remembered per browser |
| Compass mode | **COMPASS** button. Needs an `https://` address (Nabu Casa, a Cloudflare tunnel, DuckDNS and similar all work) and a phone with a compass. On a local `http://` address the radar works but the button explains that it needs https. Tested on Android over https |

<img src="docs/themes.webp" alt="The radar in the Day, Neon and Colour-blind safe themes" width="760">

**On a phone:** the full radar, two filters with the compass on, and the planes you track.

<img src="docs/phone.webp" alt="Sky Above on a phone in the Radar green and Catppuccin themes, with rain showing, at 58 and 115 miles" width="760">

Card options:

```yaml
type: custom:flight-radar-card
entity: sensor.flights_overhead   # required
title: SKY ABOVE                  # optional heading
theme: tokyo                      # optional: neon (default), tokyo, catppuccin, dracula, green, amber, night, day, safe or auto
map: false                        # optional, removes the map and its button
fit: false                        # optional, stops the radar sizing itself to the window
```

## Troubleshooting
| Problem | Check |
|---|---|
| "Already in the Marketplace" | The old card is still on the list. See steps 2 and 3 of [Moving from version 1](#moving-from-version-1) |
| Sky Above is not under **Add integration** | It was added as **Dashboard**, or never removed from **Custom repositories**. Do steps 2 to 4 of [Moving from version 1](#moving-from-version-1). Otherwise a restart is still waiting |
| Sky Above has no entities | It is waiting for the restart. Look under **Settings > Repairs** |
| `Custom element doesn't exist: flight-radar-card` | Refresh the browser. In the phone app, close and reopen it |
| No Track buttons | You are still on version 1, or the browser holds the old card. Refresh it |
| `No live data` | Home Assistant can reach `opendata.adsb.fi` and `api.adsb.lol` |
| `No public route` | Normal for private, charter and training flights |
| No aircraft | Choose a larger range and check your home location |
| No alerts | The test alert arrives, the switch is on, and the range is at least the alert distance |

## Notes
- **Privacy:** only your position rounded to about 1 km, and the codes and callsigns of nearby aircraft, leave your home. For flights without a
  sure route, the plane's own position, rounded the same way, goes to adsb.im without encryption, as it only accepts that. The
  map layer and fonts load from OpenStreetMap and Google Fonts. With **RAIN ON**, your browser asks RainViewer for the
  rain picture over your area, which tells it roughly where you are.
- **Sharing screenshots:** the radar is centred on your home. Use the 58 mile range, or turn the map off.
- **Outside the UK:** police aircraft on the Plane-Alert list are recognised everywhere. Police and air ambulance
  callsigns are built in for the UK, Germany, France, Spain, Switzerland, Scandinavia and some others. Add your own for the
  rest, see [Alerts](#alerts).
- Data: [adsb.fi](https://adsb.fi) (personal, non-commercial use), adsb.lol, adsbdb.com. Check their terms. Routes come from [Virtual Radar Server's standing data](https://github.com/vradarserver/standing-data) (CC0), served by adsb.lol, with adsbdb.com as the fallback. Flights that neither knows, or where the two disagree, are asked from [adsb.im](https://adsb.im) (non-commercial use), all in one request and at most once every 30 seconds. Notable aircraft come from [Plane-Alert](https://github.com/sdr-enthusiasts/plane-alert-db) by SDR-Enthusiasts and contributors, under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Your Home Assistant downloads it directly, and it is not included in this repository. Airline and operator names come from the [Mictronics aircraft database](https://www.mictronics.de/aircraft-database/) (as packaged in [tar1090-db](https://github.com/wiedehopf/tar1090-db)), under the [Open Data Commons Attribution License](https://opendatacommons.org/licenses/by/1-0/), also downloaded directly.

## Contributors
| Who | What |
|---|---|
| [Jude Vincy](https://github.com/judevincy) | Author and maintainer |
| [Jeremy Igoe](https://www.facebook.com/jezigoe) | Original idea and spec |

## Support
Sky Above is free. If it is useful to you, you can [buy me a coffee](https://buymeacoffee.com/judev).
