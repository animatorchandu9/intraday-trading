import pandas as pd
import config
from indicators import detect_price_action, is_price_near_zone


def compute_oi_metrics(quotes: dict, ce_symbols: list, pe_symbols: list, baseline_oi: dict) -> dict:
    total_ce_oi = total_pe_oi = 0
    ce_oi_chg = pe_oi_chg = 0
    for sym in ce_symbols:
        oi = quotes.get(f"NFO:{sym}", {}).get("oi", 0)
        total_ce_oi += oi
        ce_oi_chg += oi - baseline_oi.get(sym, oi)
    for sym in pe_symbols:
        oi = quotes.get(f"NFO:{sym}", {}).get("oi", 0)
        total_pe_oi += oi
        pe_oi_chg += oi - baseline_oi.get(sym, oi)
    pcr = (total_pe_oi / total_ce_oi) if total_ce_oi > 0 else 1.0
    return {"pcr": round(pcr, 2), "ce_oi_chg": ce_oi_chg, "pe_oi_chg": pe_oi_chg}


def evaluate_signal(df: pd.DataFrame, levels: dict, oi_metrics: dict) -> tuple[str | None, str]:
    row = df.iloc[-2]
    prev_row = df.iloc[-3]

    near_zone, zone_name = is_price_near_zone(row["close"], levels, row["vwap"], config.ZONE_TOLERANCE_PCT)
    if not near_zone:
        return None, "Not near key zone"
    if pd.isna(row["vol_sma20"]) or row["volume"] < (config.VOL_MULTIPLIER * row["vol_sma20"]):
        return None, f"Low volume at {zone_name}"

    pa = detect_price_action(row, prev_row)
    long_score = (
        int(pd.notna(row["vwap"]) and row["close"] > row["vwap"] and row["ema20"] > row["ema50"])
        + int(oi_metrics["pcr"] >= 1.1)
        + int(oi_metrics["pe_oi_chg"] > oi_metrics["ce_oi_chg"])
        + int(pa == "BULLISH")
    )
    short_score = (
        int(pd.notna(row["vwap"]) and row["close"] < row["vwap"] and row["ema20"] < row["ema50"])
        + int(oi_metrics["pcr"] <= 0.9)
        + int(oi_metrics["ce_oi_chg"] > oi_metrics["pe_oi_chg"])
        + int(pa == "BEARISH")
    )

    if long_score >= config.MIN_CONFLUENCE_SCORE and long_score > short_score:
        return "CE", f"CE @ {zone_name} score={long_score}/4 pcr={oi_metrics['pcr']}"
    if short_score >= config.MIN_CONFLUENCE_SCORE and short_score > long_score:
        return "PE", f"PE @ {zone_name} score={short_score}/4 pcr={oi_metrics['pcr']}"
    return None, f"No confluence @ {zone_name} (L:{long_score}, S:{short_score})"


def select_strike_by_premium(quotes: dict, symbols: list) -> dict | None:
    mid = (config.MIN_OPTION_PREMIUM + config.MAX_OPTION_PREMIUM) / 2.0
    matches = []
    for sym in symbols:
        ltp = quotes.get(f"NFO:{sym}", {}).get("last_price", 0.0)
        if config.MIN_OPTION_PREMIUM <= ltp <= config.MAX_OPTION_PREMIUM:
            matches.append({"tradingsymbol": sym, "ltp": ltp, "diff": abs(ltp - mid)})
    matches.sort(key=lambda x: x["diff"])
    return matches[0] if matches else None
