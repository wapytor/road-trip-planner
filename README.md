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
