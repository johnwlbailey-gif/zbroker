import os
import time
import requests
from datetime import datetime

def _load_finnhub_key() -> str:
    key = os.getenv("FINNHUB_API_KEY", "").strip()
    if key:
        return key

    try:
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "finnhub_key.txt")
        if os.path.exists(path):
            return open(path, "r", encoding="utf-8").read().strip()
    except Exception:
        pass

    return ""


FINNHUB_KEY = _load_finnhub_key()
BASE = "https://finnhub.io/api/v1"


# LIVE PRICE (Finnhub)

def fetch_latest_price(symbol: str):
    """
    Finnhub quote endpoint.
    Returns float or None.
    Docs: GET /quote?symbol=...&token=...  :contentReference[oaicite:2]{index=2}
    """
    symbol = (symbol or "").upper().strip()
    if not symbol or not FINNHUB_KEY:
        return None

    url = f"{BASE}/quote"
    params = {"symbol": symbol, "token": FINNHUB_KEY}

    try:
        r = requests.get(url, params=params, timeout=12)
        if r.status_code == 429:
            # rate limit exceeded
            return None
        r.raise_for_status()
        data = r.json()

        # Finnhub returns keys like:
        # c=current, h=high, l=low, o=open, pc=prev close, t=timestamp
        price = data.get("c", None)
        if price is None:
            return None

        price = float(price)
        # Finnhub sometimes returns 0 if symbol is invalid/unavailable
        return price if price > 0 else None

    except Exception:
        return None


# =========================
# HISTORICAL (Finnhub candles)
# =========================
from datetime import datetime, timedelta

def fetch_historical_close_prices(symbol: str, start_date: str, end_date: str, interval: str = "1d"):
    """
    Reliable daily closes for ZBroker lookback.
    - end_date is treated as inclusive
    - tries Finnhub candles, falls back to yfinance
    - if both fail, raises a clear error
    """
    symbol = (symbol or "").upper().strip()
    if not symbol:
        return []

    # --- validate dates ---
    try:
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
    except Exception:
        raise ValueError("Dates must be in YYYY-MM-DD format (e.g. 2024-01-01).")

    if end_dt <= start_dt:
        raise ValueError("End date must be after start date.")

    # yfinance end is exclusive -> add 1 day
    end_dt_inclusive = end_dt + timedelta(days=1)

    # -------- 1) Finnhub candles ----------
    try:
        if FINNHUB_KEY:
            start_ts = int(start_dt.timestamp())
            end_ts = int(end_dt_inclusive.timestamp())

            url = f"{BASE}/stock/candle"
            params = {
                "symbol": symbol,
                "resolution": "D",  # daily only for lookback
                "from": start_ts,
                "to": end_ts,
                "token": FINNHUB_KEY
            }

            r = requests.get(url, params=params, timeout=12)
            if r.status_code != 429:
                r.raise_for_status()
                data = r.json()

                if data.get("s") == "ok":
                    closes = data.get("c", [])
                    times = data.get("t", [])
                    if closes and times and len(closes) == len(times):
                        out = []
                        for t, c in zip(times, closes):
                            date_iso = datetime.utcfromtimestamp(int(t)).date().isoformat()
                            out.append((date_iso, float(c)))
                        return out
    except Exception:
        pass

    # -------- 2) yfinance fallback ----------
    try:
        import yfinance as yf
        df = yf.download(
            symbol,
            start=start_dt.date().isoformat(),
            end=end_dt_inclusive.date().isoformat(),
            interval="1d",
            auto_adjust=True,
            progress=False
        )

        if df is None or df.empty:
            raise RuntimeError(f"yfinance returned 0 rows for {symbol} in {start_date} → {end_date}")

        out = []
        for idx, row in df.iterrows():
            close_val = row["Close"]
            if hasattr(close_val, "iloc"):
                close_val = close_val.iloc[0]
            out.append((idx.to_pydatetime().date().isoformat(), float(close_val)))

        return out

    except Exception as e:
        raise RuntimeError(f"Historical fetch failed for {symbol}. Reason: {e}")
