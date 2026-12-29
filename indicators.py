import pandas as pd


def calculate_pivots_and_cpr(prev_high: float, prev_low: float, prev_close: float) -> dict:
    pivot = (prev_high + prev_low + prev_close) / 3.0
    bc = (prev_high + prev_low) / 2.0
    tc = (pivot - bc) + pivot
    return {
        "P": pivot,
        "TC": max(tc, bc),
        "BC": min(tc, bc),
        "R1": (2 * pivot) - prev_low,
        "S1": (2 * pivot) - prev_high,
        "R2": pivot + (prev_high - prev_low),
        "S2": pivot - (prev_high - prev_low),
        "PDH": prev_high,
        "PDL": prev_low,
    }


def add_intraday_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    typical_price = (df["high"] + df["low"] + df["close"]) / 3.0
    cum_vol = df["volume"].replace(0, pd.NA).cumsum()
    df["vwap"] = (typical_price * df["volume"]).cumsum() / cum_vol
    df["ema20"] = df["close"].ewm(span=20, adjust=False).mean()
    df["ema50"] = df["close"].ewm(span=50, adjust=False).mean()
    df["vol_sma20"] = df["volume"].rolling(20).mean()
    return df


def is_price_near_zone(price: float, levels: dict, vwap: float, tolerance_pct: float) -> tuple[bool, str]:
    zones = {**levels, "VWAP": vwap}
    for name, lvl in zones.items():
        if lvl and pd.notna(lvl) and lvl > 0 and abs(price - lvl) / lvl <= tolerance_pct:
            return True, name
    return False, ""


def detect_price_action(row: pd.Series, prev_row: pd.Series) -> str:
    body = abs(row["close"] - row["open"])
    candle_range = max(row["high"] - row["low"], 0.01)
    upper_wick = row["high"] - max(row["open"], row["close"])
    lower_wick = min(row["open"], row["close"]) - row["low"]

    if (row["close"] > row["open"] and body / candle_range >= 0.55 and row["close"] > prev_row["high"]) or (
        lower_wick >= 2 * body and row["close"] >= row["open"]
    ):
        return "BULLISH"
    if (row["close"] < row["open"] and body / candle_range >= 0.55 and row["close"] < prev_row["low"]) or (
        upper_wick >= 2 * body and row["close"] <= row["open"]
    ):
        return "BEARISH"
    return "NEUTRAL"
