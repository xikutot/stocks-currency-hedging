from urllib.request import urlopen

import pandas as pd

from hedging import columns as col
from hedging import paths

INTEREST_RATE = "3M interbank rate"
BOND_YIELD = "10y government bond yield"
EXCHANGE_RATE = "Exchange rate"

FRED_SERIES = pd.DataFrame(
    {
        INTEREST_RATE: [
            "IR3TIB01USM156N", "IR3TIB01EZM156N", "IR3TIB01JPM156N",
            "IR3TIB01GBM156N", "IR3TIB01CAM156N", "IR3TIB01CHM156N",
        ],
        BOND_YIELD: [
            "IRLTLT01USM156N", "IRLTLT01EZM156N", "IRLTLT01JPM156N",
            "IRLTLT01GBM156N", "IRLTLT01CAM156N", "IRLTLT01CHM156N",
        ],
        EXCHANGE_RATE: [None, "DEXUSEU", "DEXJPUS", "DEXUSUK", "DEXCAUS", "DEXSZUS"],
    },
    index=col.CURRENCIES,
)
USD_PER_UNIT = {"DEXUSEU", "DEXUSUK"}

FRED_ID = "FRED series"
CONTENTS = "contents"
COMMODITY_SERIES = pd.DataFrame(
    {
        FRED_ID: ["DCOILBRENTEU", "DHHNGSP", "PNGASEUUSDM", "PCOPPUSDM", "PWHEAMTUSDM", "PCOFFOTMUSDM"],
        CONTENTS: [
            "Brent crude oil spot price, Europe, USD per barrel, daily (EIA)",
            "Henry Hub natural gas spot price, USA, USD per million Btu, daily (EIA)",
            "Benchmark price of natural gas in the EU, USD per million Btu, monthly average (IMF)",
            "Benchmark price of copper, USD per metric ton, monthly average (IMF)",
            "Benchmark price of wheat, USD per metric ton, monthly average (IMF)",
            "Benchmark price of Other Mild Arabica coffee, US cents per pound, monthly average (IMF)",
        ],
    },
    index=col.COMMODITY_MARKETS,
)

MSCI_FILE = "MSCI_gross_stock_returns_USD.csv"
MSCI_COLUMNS = dict(zip(
    [
        "USA Standard (Large+Mid Cap)", "EMU Standard (Large+Mid Cap)",
        "JAPAN Standard (Large+Mid Cap)", "UNITED KINGDOM Standard (Large+Mid Cap)",
        "CANADA Standard (Large+Mid Cap)", "SWITZERLAND Standard (Large+Mid Cap)",
    ],
    col.MARKETS,
))


def fred_url(series_id: str) -> str:
    return f"https://fred.stlouisfed.org/series/{series_id}"


def fetch_fred() -> None:
    """Download every FRED series into the raw data directory."""
    for series_id in [*FRED_SERIES.stack().dropna(), *COMMODITY_SERIES[FRED_ID]]:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
        (paths.RAW_DATA_DIR / f"{series_id}.csv").write_bytes(urlopen(url).read())


def read_fred(series_id: str) -> pd.Series:
    path = paths.RAW_DATA_DIR / f"{series_id}.csv"
    return pd.read_csv(path, index_col=0, parse_dates=True).squeeze("columns")


def read_msci() -> pd.DataFrame:
    path = paths.RAW_DATA_DIR / MSCI_FILE
    return pd.read_csv(path, index_col=0, parse_dates=True).rename(columns=MSCI_COLUMNS)
