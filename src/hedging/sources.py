from urllib.request import urlopen

import pandas as pd

from hedging import columns as col
from hedging import paths

INTEREST_RATE = "3M interbank rate"
BOND_YIELD = "10y government bond yield"
EXCHANGE_RATE = "Exchange rate"
COMMODITY = "Commodity price"
FRED_ID = "FRED series"
CONTENTS = "contents"

_AREAS = dict(zip(
    col.CURRENCIES,
    ["United States", "euro area", "Japan", "United Kingdom", "Canada", "Switzerland"],
    strict=True,
))
_RATE_IDS = [
    "IR3TIB01USM156N", "IR3TIB01EZM156N", "IR3TIB01JPM156N", "IR3TIB01GBM156N", "IR3TIB01CAM156N", "IR3TIB01CHM156N",
]
_YIELD_IDS = [
    "IRLTLT01USM156N", "IRLTLT01EZM156N", "IRLTLT01JPM156N", "IRLTLT01GBM156N", "IRLTLT01CAM156N", "IRLTLT01CHM156N",
]
_EXCHANGE_RATES = {
    "EUR": ("DEXUSEU", "US dollars per euro"),
    "JPY": ("DEXJPUS", "Japanese yen per US dollar"),
    "GBP": ("DEXUSUK", "US dollars per pound sterling"),
    "CAD": ("DEXCAUS", "Canadian dollars per US dollar"),
    "CHF": ("DEXSZUS", "Swiss francs per US dollar"),
}
# Where FRED has daily prices they are used, read at the month-end, because monthly averages smooth
# the returns. Gold, silver and platinum are not on FRED.
_COMMODITIES = {
    "Brent crude": ("DCOILBRENTEU", "Brent crude oil spot price, Europe, USD per barrel, daily (EIA)"),
    "US gas": ("DHHNGSP", "Henry Hub natural gas spot price, USA, USD per million Btu, daily (EIA)"),
    "EU gas": ("PNGASEUUSDM", "Benchmark price of natural gas in the EU, USD per million Btu, monthly average (IMF)"),
    "Copper": ("PCOPPUSDM", "Benchmark price of copper, USD per metric ton, monthly average (IMF)"),
    "Wheat": ("PWHEAMTUSDM", "Benchmark price of wheat, USD per metric ton, monthly average (IMF)"),
    "Coffee": (
        "PCOFFOTMUSDM", "Benchmark price of Other Mild Arabica coffee, US cents per pound, monthly average (IMF)"
    ),
}

_SOURCES = {
    **{
        (INTEREST_RATE, c): (series_id, f"3-month interbank rate, {_AREAS[c]}, percent a year, monthly (OECD)")
        for c, series_id in zip(col.CURRENCIES, _RATE_IDS, strict=True)
    },
    **{
        (BOND_YIELD, c): (
            series_id,
            f"10-year government bond yield, {_AREAS[c]}"
            + (" (aggregate of member countries)" if c == "EUR" else "")
            + ", percent a year, monthly (OECD)",
        )
        for c, series_id in zip(col.CURRENCIES, _YIELD_IDS, strict=True)
    },
    **{
        (EXCHANGE_RATE, c): (series_id, f"{quote}, daily noon buying rate in New York (Federal Reserve)")
        for c, (series_id, quote) in _EXCHANGE_RATES.items()
    },
    **{(COMMODITY, name): source for name, source in _COMMODITIES.items()},
}
FRED_SOURCES = pd.DataFrame(
    list(_SOURCES.values()),
    index=pd.MultiIndex.from_tuples(list(_SOURCES), names=["kind", "name"]),
    columns=[FRED_ID, CONTENTS],
)
assert list(FRED_SOURCES.loc[COMMODITY].index) == col.COMMODITY_MARKETS
USD_PER_UNIT = {"DEXUSEU", "DEXUSUK"}

MSCI_FILE = "MSCI_gross_stock_returns_USD.csv"
MSCI_COLUMNS = dict(zip(
    [
        "USA Standard (Large+Mid Cap)", "EMU Standard (Large+Mid Cap)",
        "JAPAN Standard (Large+Mid Cap)", "UNITED KINGDOM Standard (Large+Mid Cap)",
        "CANADA Standard (Large+Mid Cap)", "SWITZERLAND Standard (Large+Mid Cap)",
    ],
    col.MARKETS,
    strict=True,
))


def fred_url(series_id: str) -> str:
    return f"https://fred.stlouisfed.org/series/{series_id}"


def fetch_fred() -> None:
    """Download every FRED series into the raw data directory."""
    for series_id in FRED_SOURCES[FRED_ID]:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
        (paths.RAW_DATA_DIR / f"{series_id}.csv").write_bytes(urlopen(url).read())


def read_fred(series_id: str) -> pd.Series:
    path = paths.RAW_DATA_DIR / f"{series_id}.csv"
    return pd.read_csv(path, index_col=0, parse_dates=True)[series_id]


def read_msci() -> pd.DataFrame:
    path = paths.RAW_DATA_DIR / MSCI_FILE
    return pd.read_csv(path, index_col=0, parse_dates=True).rename(columns=MSCI_COLUMNS)
