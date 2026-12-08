"""Build fuel.json: average pump prices per country (and US state), per litre.

Real weekly averages:
  - EU 27 .......... European Commission Weekly Oil Bulletin (prices with taxes, EUR)
  - United States .. US EIA weekly retail gasoline (by state / PADD region) and diesel (by PADD)
  - United Kingdom . UK government weekly road fuel prices (pence per litre)
Everywhere else: a baseline of typical prices (USD/litre), scaled by how far this week's real
prices sit from their own baselines, so estimates follow world price moves. Marked "est".

Run weekly by .github/workflows/fuel.yml. Needs: pip install xlrd openpyxl
"""
import csv, io, json, re, statistics, sys, urllib.request, datetime

UA = {"User-Agent": "Mozilla/5.0 (road-trip-planner fuel data builder)"}
GAL = 3.785411784


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


EU_URL = ("https://energy.ec.europa.eu/document/download/264c2d0f-f161-4ea3-a777-78faae59bea0_en"
          "?filename=Weekly%20Oil%20Bulletin%20Prices%20History%20maticni%204web.xlsx")
EIA_GAS = "https://www.eia.gov/petroleum/gasdiesel/xls/pswrgvwall.xls"
EIA_DSL = "https://www.eia.gov/petroleum/gasdiesel/xls/psw18vwall.xls"
UK_PAGE = "https://www.gov.uk/government/statistics/weekly-road-fuel-prices"

EU_CC = {"Austria": "AT", "Belgium": "BE", "Bulgaria": "BG", "Croatia": "HR", "Cyprus": "CY", "Czechia": "CZ",
         "Czech Republic": "CZ", "Denmark": "DK", "Estonia": "EE", "Finland": "FI", "France": "FR", "Germany": "DE",
         "Greece": "GR", "Hungary": "HU", "Ireland": "IE", "Italy": "IT", "Latvia": "LV", "Lithuania": "LT",
         "Luxembourg": "LU", "Malta": "MT", "Netherlands": "NL", "Poland": "PL", "Portugal": "PT", "Romania": "RO",
         "Slovakia": "SK", "Slovenia": "SI", "Spain": "ES", "Sweden": "SE"}

# US states -> EIA PADD sub-region used when EIA has no state series
PADD = {"1A": "CT ME MA NH RI VT", "1B": "DE DC MD NJ NY PA", "1C": "FL GA NC SC VA WV",
        "2": "IL IN IA KS KY MI MN MO NE ND SD OH OK TN WI", "3": "AL AR LA MS NM TX",
        "4": "CO ID MT UT WY", "5": "AK AZ CA HI NV OR WA"}
STATES = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
          "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
          "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
          "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts",
          "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana",
          "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
          "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
          "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
          "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
          "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming"}
REGION_WORDS = {"1A": "New England", "1B": "Central Atlantic", "1C": "Lower Atlantic", "2": "Midwest",
                "3": "Gulf Coast", "4": "Rocky Mountain", "5": "West Coast"}

# Typical pump prices, USD per litre (petrol, diesel). Used only where no real weekly data exists,
# after scaling by this week's real-vs-baseline ratio. Countries with real data are listed too
# so the ratio can be measured.
BASE = {
    "US": (.90, .98), "GB": (1.80, 1.85), "DE": (1.90, 1.75), "FR": (1.95, 1.85), "ES": (1.70, 1.60),
    "IT": (1.95, 1.85), "NL": (2.15, 1.85), "PL": (1.55, 1.55), "AT": (1.70, 1.65), "BE": (1.85, 1.85),
    "PT": (1.85, 1.70), "IE": (1.90, 1.80), "SE": (1.85, 1.90), "DK": (2.10, 1.85), "FI": (1.95, 1.85),
    "GR": (2.00, 1.70), "CZ": (1.60, 1.55), "HU": (1.60, 1.60),
    "CA": (1.15, 1.20), "MX": (1.25, 1.30), "NO": (2.10, 1.95), "CH": (1.95, 2.00), "IS": (2.20, 2.10),
    "RS": (1.65, 1.70), "BA": (1.45, 1.50), "ME": (1.55, 1.50), "MK": (1.45, 1.40), "AL": (1.85, 1.80),
    "TR": (1.30, 1.35), "UA": (1.30, 1.30), "MD": (1.35, 1.30), "GE": (1.10, 1.10), "AM": (1.15, 1.15),
    "AZ": (.60, .60), "RU": (.70, .75), "BY": (.80, .85), "KZ": (.50, .60), "IL": (1.90, 1.90),
    "JO": (1.25, .95), "LB": (1.00, 1.00), "EG": (.35, .30), "MA": (1.35, 1.20), "TN": (.85, .70),
    "DZ": (.35, .22), "SA": (.62, .45), "AE": (.75, .80), "QA": (.55, .55), "KW": (.33, .33), "OM": (.60, .65),
    "BH": (.53, .50), "IQ": (.55, .50), "ZA": (1.20, 1.15), "NA": (1.15, 1.10), "BW": (1.05, 1.05),
    "KE": (1.35, 1.25), "TZ": (1.20, 1.15), "UG": (1.30, 1.20), "RW": (1.35, 1.30), "ET": (.65, .65),
    "NG": (.75, .95), "GH": (1.05, 1.10), "SN": (1.40, 1.20), "CI": (1.30, 1.15), "ZM": (1.25, 1.20),
    "ZW": (1.55, 1.55), "MZ": (1.35, 1.25), "MU": (1.35, 1.15), "MG": (1.15, 1.10), "IN": (1.25, 1.12),
    "PK": (.95, 1.00), "BD": (1.05, .95), "LK": (1.20, 1.10), "NP": (1.30, 1.15), "CN": (1.10, .98),
    "HK": (2.95, 2.50), "TW": (.95, .85), "JP": (1.15, 1.00), "KR": (1.25, 1.12), "MN": (.75, .85),
    "TH": (1.05, .92), "VN": (.85, .75), "KH": (1.10, 1.05), "LA": (1.30, 1.20), "MM": (1.15, 1.10),
    "MY": (.45, .50), "SG": (2.10, 1.90), "ID": (.65, .45), "PH": (1.05, .95), "AU": (1.25, 1.30),
    "NZ": (1.65, 1.25), "FJ": (1.25, 1.20), "PG": (1.30, 1.30), "BR": (1.15, 1.10), "AR": (1.10, 1.10),
    "CL": (1.30, 1.05), "CO": (.95, .75), "PE": (1.10, 1.05), "EC": (.65, .45), "BO": (.54, .54),
    "UY": (1.80, 1.50), "PY": (1.05, 1.00), "VE": (.50, .50), "CR": (1.30, 1.20), "PA": (.95, .90),
    "GT": (.95, .90), "HN": (1.05, 1.00), "NI": (1.20, 1.10), "SV": (1.00, .95), "DO": (1.40, 1.30),
    "JM": (1.40, 1.35), "TT": (.75, .40), "BS": (1.50, 1.50), "BZ": (1.45, 1.40),
}


def r3(x):
    return round(float(x), 3)


def eu():
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(get(EU_URL)), read_only=True, data_only=True)
    rows = list(wb.worksheets[0].iter_rows(values_only=True))
    date = next((r[0] for r in rows[:5] if isinstance(r[0], datetime.datetime)), None)
    out = {}
    for r in rows:
        cc = EU_CC.get(str(r[0] or "").strip())
        if cc and isinstance(r[1], (int, float)) and isinstance(r[2], (int, float)):
            out[cc] = [r3(r[1] / 1000), r3(r[2] / 1000), "EUR", "eu"]   # EUR per 1000 L -> per L
    if len(out) < 20:
        raise RuntimeError(f"EU bulletin parse looks wrong ({len(out)} countries)")
    return out, date.date().isoformat() if date else None


def eia_sheet(data, sheet):
    import xlrd
    sh = xlrd.open_workbook(file_contents=data).sheet_by_name(sheet)
    names = sh.row_values(2)
    last = sh.nrows - 1
    while last > 3 and not isinstance(sh.cell_value(last, 1), float):
        last -= 1
    date = xlrd.xldate_as_datetime(sh.cell_value(last, 0), 0).date().isoformat()
    series = {}
    for c in range(1, sh.ncols):
        v = sh.cell_value(last, c)
        if isinstance(v, float) and v > 0:
            series[str(names[c])] = v
    return series, date


def eia_pick(series, words):
    for name, v in series.items():
        if all(w.lower() in name.lower() for w in words):
            return v
    return None


def us():
    gas, gdate = eia_sheet(get(EIA_GAS), "Data 3")   # Regular, all areas, all formulations
    dsl, _ = eia_sheet(get(EIA_DSL), "Data 1")       # Diesel, all types
    nat_g, nat_d = eia_pick(gas, ["U.S."]), eia_pick(dsl, ["U.S."])
    if not nat_g or not nat_d:
        raise RuntimeError("EIA national series missing")
    out = {"US": [r3(nat_g / GAL), r3(nat_d / GAL), "USD", "us"]}
    for padd, codes in PADD.items():
        word = REGION_WORDS[padd]
        pg = eia_pick(gas, [word]) or nat_g
        pd = eia_pick(dsl, [word]) or nat_d
        for code in codes.split():
            state = STATES[code]
            sg = eia_pick(gas, ["Weekly " + state + " "]) if code != "WA" else eia_pick(gas, ["Washington Regular"])
            sd = eia_pick(dsl, ["Weekly " + state + " "])
            out["US-" + state] = [r3((sg or pg) / GAL), r3((sd or pd) / GAL), "USD", "us"]
    return out, gdate


def uk():
    page = get(UK_PAGE).decode("utf-8", "replace")
    m = re.search(r'https://assets\.publishing\.service\.gov\.uk/[^"]*CSV__2018[^"]*\.csv', page)
    if not m:
        raise RuntimeError("UK CSV link not found")
    rows = [r for r in csv.reader(io.StringIO(get(m.group(0)).decode("utf-8-sig"))) if r and r[0][:1].isdigit()]
    d, petrol, diesel = rows[-1][0], float(rows[-1][1]), float(rows[-1][2])
    day, mon, yr = d.split("/")
    return {"GB": [r3(petrol / 100), r3(diesel / 100), "GBP", "gb"]}, f"{yr}-{mon}-{day}"


def main(path):
    prices, src, fails = {}, {}, []
    usd_per = {}  # live rates for calibration, units per USD
    try:
        usd_per = json.loads(get("https://open.er-api.com/v6/latest/USD"))["rates"]
    except Exception as e:
        fails.append(f"rates: {e}")
    for name, fn, label in (("eu", eu, "EU Weekly Oil Bulletin"), ("us", us, "US EIA"), ("gb", uk, "UK government weekly road fuel prices")):
        try:
            p, date = fn()
            prices.update(p)
            src[name] = {"name": label, "date": date}
        except Exception as e:  # keep going: a broken source just falls back to estimates
            fails.append(f"{name}: {e}")
    # how far real prices are from their baselines this week (separately for petrol and diesel)
    ratio = [1.0, 1.0]
    if usd_per:
        for k in (0, 1):
            rs = []
            for cc, (bp, bd) in BASE.items():
                p = prices.get(cc)
                if p and usd_per.get(p[2]):
                    rs.append((p[k] / usd_per[p[2]]) / (bp, bd)[k])
            if len(rs) >= 5:
                ratio[k] = round(statistics.median(rs), 3)
    for cc, (bp, bd) in BASE.items():
        if cc not in prices:
            prices[cc] = [r3(bp * ratio[0]), r3(bd * ratio[1]), "USD", "est"]
    src["est"] = {"name": "Typical prices, adjusted to this week's real price trend", "ratio": ratio}
    out = {"updated": datetime.date.today().isoformat(), "src": src, "p": dict(sorted(prices.items()))}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    print(f"wrote {path}: {len(prices)} places, ratio {ratio}, sources {list(src)}")
    for msg in fails:
        print("WARN", msg)
    if not any(k in src for k in ("eu", "us", "gb")):
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "fuel.json")
