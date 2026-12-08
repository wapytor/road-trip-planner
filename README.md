# Road Trip Planner

A phone-first road trip planner. Plan stops, nights, things to do, detours, stays, fuel and costs in local and home currency. Everything is saved on your device; the only outside lookups are exchange rates ([ExchangeRate-API](https://www.exchangerate-api.com)), place names, forecasts and past weather ([Open-Meteo](https://open-meteo.com)), road routes ([OSRM via FOSSGIS](https://routing.openstreetmap.de)), travel guide text ([Wikivoyage](https://en.wikivoyage.org), CC BY-SA), and pump prices from `fuel.json`.

Open it on your phone and use **Add to Home Screen** to install it. It works offline after the first visit.

## Languages

English, Spanish and French. It picks your phone's language and you can change it in your profile.

## Fuel prices

`fuel.json` holds average pump prices per country (and per US state). A GitHub Action (`.github/workflows/fuel.yml`) rebuilds it every Wednesday with `scripts/build_fuel.py`, using:

- the [EU Weekly Oil Bulletin](https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en) for the 27 EU countries
- the [US EIA](https://www.eia.gov/petroleum/gasdiesel/) weekly retail prices for US states and regions
- the [UK government](https://www.gov.uk/government/statistics/weekly-road-fuel-prices) weekly road fuel prices

Prices for other countries are estimates, scaled against those real figures. Your own price in the app always wins.

## Affiliate links

Hotel, hostel and tour links are affiliate-ready. Once a program approves you, paste your ID into the `AFF` block near the top of the script in `index.html`:

| Key | Where to get it | What it does |
|---|---|---|
| `booking` | Booking.com Affiliate Partner Programme (your `aid`) | adds `aid=` to every "Hotels 8+" link |
| `awin` + `hostelworldAwin` | Awin: your publisher ID, and Hostelworld's advertiser ID | routes "Hostels" links through Awin |
| `gyg` | GetYourGuide Partner Programme (`partner_id`) | adds a "Tours" button to every stop |

While every ID is empty the links are plain and the disclosure line stays hidden. As soon as one is filled in, the "Some links earn us a small commission" line shows at the bottom of the itinerary.
