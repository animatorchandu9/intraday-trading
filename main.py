import datetime as dt
import time
import pandas as pd
from kiteconnect import KiteConnect

import config
from indicators import add_intraday_indicators, calculate_pivots_and_cpr
from strategy import compute_oi_metrics, evaluate_signal, select_strike_by_premium


def place_safe_order(kite: KiteConnect, sym: str, tx_type: str, qty: int):
    if config.PAPER_TRADE:
        print(f"[PAPER] {tx_type} {qty} NFO:{sym}")
        return f"PAPER_{int(time.time())}"
    return kite.place_order(
        variety=kite.VARIETY_REGULAR,
        exchange=kite.EXCHANGE_NFO,
        tradingsymbol=sym,
        transaction_type=tx_type,
        quantity=qty,
        product=kite.PRODUCT_MIS,
        order_type=kite.ORDER_TYPE_MARKET,
    )


def run_bot():
    if not config.API_KEY or not config.ACCESS_TOKEN:
        raise RuntimeError("Missing KITE_API_KEY or KITE_ACCESS_TOKEN in environment")

    kite = KiteConnect(api_key=config.API_KEY)
    kite.set_access_token(config.ACCESS_TOKEN)

    instruments = pd.DataFrame(kite.instruments("NFO"))
    nifty = instruments[instruments["name"] == "NIFTY"].copy()
    nifty["expiry"] = pd.to_datetime(nifty["expiry"]).dt.date
    today = dt.date.today()

    fut_row = nifty[(nifty["instrument_type"] == "FUT") & (nifty["expiry"] >= today)].sort_values("expiry").iloc[0]
    opts = nifty[(nifty["instrument_type"].isin(["CE", "PE"])) & (nifty["expiry"] >= today)]
    opts = opts[opts["expiry"] == opts["expiry"].min()]

    fut_token = int(fut_row["instrument_token"])
    qty = int(fut_row["lot_size"]) * config.LOTS
    daily = kite.historical_data(fut_token, today - dt.timedelta(days=7), today - dt.timedelta(days=1), "day")
    levels = calculate_pivots_and_cpr(daily[-1]["high"], daily[-1]["low"], daily[-1]["close"])

    spot = kite.ltp("NSE:NIFTY 50")["NSE:NIFTY 50"]["last_price"]
    atm = round(spot / 50) * 50
    strikes = [atm + i * 50 for i in range(-config.STRIKE_SCAN_RANGE, config.STRIKE_SCAN_RANGE + 1)]
    ce_syms = opts[(opts["strike"].isin(strikes)) & (opts["instrument_type"] == "CE")]["tradingsymbol"].tolist()
    pe_syms = opts[(opts["strike"].isin(strikes)) & (opts["instrument_type"] == "PE")]["tradingsymbol"].tolist()
    all_nfo = [f"NFO:{s}" for s in (ce_syms + pe_syms)]

    init_q = kite.quote(all_nfo)
    baseline_oi = {s: init_q.get(f"NFO:{s}", {}).get("oi", 0) for s in (ce_syms + pe_syms)}

    trades_today = 0
    active = None

    while True:
        now = dt.datetime.now().strftime("%H:%M")
        if now >= config.FORCE_EXIT:
            if active:
                place_safe_order(kite, active["symbol"], kite.TRANSACTION_TYPE_SELL, qty)
            break

        if active:
            ltp = kite.ltp(f"NFO:{active['symbol']}")[f"NFO:{active['symbol']}"]["last_price"]
            if ltp <= active["sl"] or ltp >= active["target"]:
                place_safe_order(kite, active["symbol"], kite.TRANSACTION_TYPE_SELL, qty)
                active = None
            time.sleep(2)
            continue

        if config.ENTRY_START <= now <= config.ENTRY_END and trades_today < config.MAX_TRADES_PER_DAY:
            candles = kite.historical_data(fut_token, dt.datetime.combine(today, dt.time(9, 15)), dt.datetime.now(), "5minute")
            if len(candles) >= 22:
                df = add_intraday_indicators(pd.DataFrame(candles))
                quotes = kite.quote(all_nfo)
                signal, note = evaluate_signal(df, levels, compute_oi_metrics(quotes, ce_syms, pe_syms, baseline_oi))
                print(f"[{now}] {note}")
                if signal in ("CE", "PE"):
                    pool = ce_syms if signal == "CE" else pe_syms
                    picked = select_strike_by_premium(quotes, pool)
                    if picked:
                        place_safe_order(kite, picked["tradingsymbol"], kite.TRANSACTION_TYPE_BUY, qty)
                        ltp = picked["ltp"]
                        active = {
                            "symbol": picked["tradingsymbol"],
                            "sl": round(ltp * (1 - config.SL_PCT_ON_OPTION), 1),
                            "target": round(ltp * (1 + config.TARGET_PCT_ON_OPTION), 1),
                        }
                        trades_today += 1
        time.sleep(15)


if __name__ == "__main__":
    run_bot()
