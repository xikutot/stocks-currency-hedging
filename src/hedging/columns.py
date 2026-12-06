CURRENCIES = ["USD", "EUR", "JPY", "GBP", "CAD", "CHF"]
MARKETS = ["US", "EMU", "JP", "UK", "CA", "CH"]
COMMODITY_MARKETS = ["Brent crude", "US gas", "EU gas", "Copper", "Wheat", "Coffee"]
# Commodity prices are quoted in USD at their sources.
DENOMINATION = {**dict(zip(MARKETS, CURRENCIES)), **dict.fromkeys(COMMODITY_MARKETS, "USD")}

STOCKS = "stocks"
BONDS = "bonds"
COMMODITIES = "commodities"
CASH = "cash"
FX = "fx"

R2 = "R²"
VOLATILITY = "volatility"
VOLATILITY_BOUND = "volatility lower bound"
R2_BOUND = "R² lower bound"
LARGEST = "largest"
LARGEST_BOUND = "bound"
DENOMINATION_HEDGE = "denomination hedge"
FITTED_DENOMINATION_HEDGE = "fitted denomination hedge"
RISK_MINIMISING_HEDGE = "risk-minimising hedge"
