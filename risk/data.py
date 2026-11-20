from pathlib import Path
import pandas as pd
import yfinance as yf

CACHE = Path(__file__).resolve().parent.parent / "data"
CACHE.mkdir(exist_ok=True)


def prices(tickers, start="2007-01-01", refresh=False) -> pd.DataFrame:
    path = CACHE / f"prices_{'_'.join(sorted(tickers))}.csv"
    if refresh or not path.exists():
        px = yf.download(list(tickers), start=start, auto_adjust=True, progress=False)["Close"]
        px.to_csv(path)
    return pd.read_csv(path, index_col=0, parse_dates=True)[list(tickers)].dropna()
