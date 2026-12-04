from urllib.request import urlopen

import pandas as pd

from hedging import paths

FRED_SERIES = pd.DataFrame(
    {
        "3M interbank rate": [
            "IR3TIB01USM156N", "IR3TIB01EZM156N", "IR3TIB01JPM156N",
            "IR3TIB01GBM156N", "IR3TIB01CAM156N", "IR3TIB01CHM156N",
        ],
        "10y government bond yield": [
            "IRLTLT01USM156N", "IRLTLT01EZM156N", "IRLTLT01JPM156N",
            "IRLTLT01GBM156N", "IRLTLT01CAM156N", "IRLTLT01CHM156N",
        ],
        "Exchange rate": [None, "DEXUSEU", "DEXJPUS", "DEXUSUK", "DEXCAUS", "DEXSZUS"],
    },
    index=["USD", "EUR", "JPY", "GBP", "CAD", "CHF"],
)


def fetch_fred() -> None:
    """Download every FRED series into the raw data directory."""
    for series_id in FRED_SERIES.stack().dropna():
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
        # Saved byte for byte, so the git diff of a refresh shows exactly which
        # rows FRED added or revised, and git history records each vintage.
        (paths.RAW_DATA_DIR / f"{series_id}.csv").write_bytes(urlopen(url).read())
