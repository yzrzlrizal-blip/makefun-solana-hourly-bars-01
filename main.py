"""Free Solana Hourly Bars Sprint II entry: relative-strength rotation.

Every six hourly bars the bot ranks the seven symbols by their 24-hour
return, holds the strongest four at roughly equal weight (just under
the 25 percent per-symbol cap), and sells anything that falls out of
the top four. Between rebalances a held symbol that drops more than
5 percent in six hours is sold outright, which caps the drawdown a
single bad leg can inflict. When the whole board is falling hard the
bot holds only the two least-weak symbols at half weight and keeps
the rest in cash, so a broad sell-off costs far less than holding
everything, while a rising board is still fully invested.

The wire protocol is the kit SDK vendored under vendor/; this file is
only the strategy. Everything is deterministic: scores are computed
from closes alone and ties break on the symbol name.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

LOOKBACK = 24          # bars of history behind each ranking
HOLD = 4               # symbols held at once
TARGET_BPS = 2400      # per-symbol target weight, under the 2500 cap
REBALANCE_EVERY = 6    # bars between rotations
STOP_6H = -0.05        # six-hour drop that forces an exit
RISK_OFF_MEDIAN = -0.06  # median 24h return that halves exposure
SLIPPAGE_BPS = 300
MIN_NOTIONAL = 1_000_000  # one USDC in quote units

closes = {}


def record(batch):
    for bar in batch.get("bars", []):
        closes.setdefault(bar["symbol"], []).append(int(bar["c"]))


def ret(symbol, bars):
    series = closes.get(symbol, [])
    if len(series) <= bars or series[-1 - bars] <= 0:
        return None
    return series[-1] / series[-1 - bars] - 1.0


def score(symbol):
    # Use the full day once it exists; before that, rank on whatever
    # history there is (at least eight bars) rather than sitting in
    # cash through the first day of a window with no warm-up.
    lookback = min(LOOKBACK, len(closes.get(symbol, [])) - 1)
    if lookback < 8:
        return None
    day = ret(symbol, lookback)
    if day is None:
        return None
    series = closes[symbol][-(lookback + 1):]
    steps = [math.log(b / a) for a, b in zip(series, series[1:]) if a > 0 and b > 0]
    if len(steps) < lookback // 2:
        return None
    mean = sum(steps) / len(steps)
    vol = math.sqrt(sum((s - mean) ** 2 for s in steps) / len(steps))
    base = day / (vol * math.sqrt(lookback) + 0.01)
    # Tilt toward whatever is still rising now, not just yesterday:
    # a stale 24-hour winner that has already rolled over ranks lower.
    six = ret(symbol, 6)
    if six is not None:
        base += 0.5 * six / (vol * math.sqrt(6) + 0.01)
    return base


def sell_order(state, symbol, fraction=1.0):
    held = state.positions.get(symbol)
    if not held or held.qty <= 0:
        return None
    qty = int(held.qty * fraction)
    if qty <= 0:
        return None
    return {"side": "sell", "symbol": symbol, "qty": qty,
            "max_slippage_bps": SLIPPAGE_BPS}


def on_batch(state, batch):
    record(batch)
    if state.warming_up:
        return []
    orders = []
    # Hard stop between rebalances: a collapsing leg leaves at once.
    stopped = set()
    for symbol in sorted(state.positions):
        six = ret(symbol, 6)
        if six is not None and six < STOP_6H:
            order = sell_order(state, symbol)
            if order:
                orders.append(order)
                stopped.add(symbol)
    if state.seq % REBALANCE_EVERY != 0:
        return orders
    ranked = []
    for symbol in sorted(state.symbols):
        value = score(symbol)
        if value is not None:
            span = min(LOOKBACK, len(closes.get(symbol, [])) - 1)
            ranked.append((value, ret(symbol, span), symbol))
    if len(ranked) < HOLD:
        return orders
    ranked.sort(key=lambda row: (-row[0], row[2]))
    day_returns = sorted(row[1] for row in ranked)
    median = day_returns[len(day_returns) // 2]
    if median < RISK_OFF_MEDIAN and ranked[0][1] < 0:
        targets = {row[2]: TARGET_BPS // 2 for row in ranked[:2]}
    else:
        targets = {row[2]: TARGET_BPS for row in ranked[:HOLD]}
    # Sell whatever is no longer wanted, or is far above target.
    for symbol in sorted(state.positions):
        if symbol in stopped:
            continue
        held_value = state.value(symbol, state.positions[symbol].qty)
        target_value = state.equity * targets.get(symbol, 0) // 10_000
        if symbol not in targets:
            order = sell_order(state, symbol)
            if order:
                orders.append(order)
        elif held_value > target_value * 5 // 4 and held_value > 0:
            excess = 1.0 - target_value / held_value
            order = sell_order(state, symbol, excess)
            if order:
                orders.append(order)
    # Buy up to target with the cash on hand; sell proceeds land next
    # bar, so size buys against cash alone and top up next rotation.
    cash = state.cash
    for symbol in sorted(targets, key=lambda s: -targets[s]):
        if symbol in stopped:
            continue
        held = state.positions.get(symbol)
        held_value = state.value(symbol, held.qty) if held else 0
        target_value = state.equity * targets[symbol] // 10_000
        want = target_value - held_value
        spend = min(want, cash, state.weight_room(symbol))
        if spend >= MIN_NOTIONAL:
            orders.append({"side": "buy", "symbol": symbol,
                           "notional_quote_units": spend,
                           "max_slippage_bps": SLIPPAGE_BPS})
            cash -= spend
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
