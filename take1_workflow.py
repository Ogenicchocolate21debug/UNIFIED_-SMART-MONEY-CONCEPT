"""Original offline SMC + ICT workflow draft. Python 3.10+, standard library."""

import argparse
import csv
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from news_calendar import Calendar

D = Decimal


@dataclass(frozen=True)
class Bar:
    at: datetime
    open: D
    high: D
    low: D
    close: D


@dataclass(frozen=True)
class Spec:
    tick: D
    tick_value: D  # Account currency per tick per lot.
    lot_step: D
    min_lot: D
    max_lot: D
    fee_per_lot: D  # Round trip, excluding spread and slippage.
    friction_ticks: D  # Round-trip spread and slippage approximation.

    def pnl(self, price_distance, lots):
        return price_distance / self.tick * self.tick_value * lots

    @property
    def cost_per_lot(self):
        return self.friction_ticks * self.tick_value + self.fee_per_lot


@dataclass(frozen=True)
class Plan:
    key: str
    side: int
    entry: D
    stop: D
    target: D
    lots: D
    initial_risk: D
    expires: int


def read_bars(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            yield Bar(datetime.fromisoformat(row["time"].replace("Z", "+00:00")),
                      *(D(row[k]) for k in ("open", "high", "low", "close")))


def fixture():
    """Invented price series with one long trade and one stop loss."""
    first = datetime(2026, 12, 10, 8, tzinfo=timezone.utc)
    data = [
        (101, 103, 100, 102), (102, 105, 101, 104),
        (104, 104, 99, 102), (102, 107, 102, 106),
        (107, 109, 106, 108), (108, 109, 105, 106),
        (107, 108, 97, 98),
    ]
    for i, row in enumerate(data):
        yield Bar(first + timedelta(minutes=i), *map(D, row))


def replay(bars, spec, symbol, mode, risk_budget, day_stop, emit):
    """Process fills before observing this bar's closing signal."""
    pending = active = reversal = previous = None
    history = []
    results = []
    closed_today = D(0)
    trading_day = None
    prague = ZoneInfo("Europe/Prague")
    for i, bar in enumerate(bars):
        prices = (bar.open, bar.high, bar.low, bar.close)
        if (bar.at.utcoffset() is None or (previous and bar.at <= previous)
                or any(not p.is_finite() or p <= 0 or p % spec.tick for p in prices)
                or not bar.low <= min(bar.open, bar.close)
                or not bar.high >= max(bar.open, bar.close)):
            raise ValueError(f"Bad or out-of-order OHLC row {i + 1}")
        previous = bar.at
        day = bar.at.astimezone(prague).date()
        if day != trading_day:
            if pending:
                emit(bar, "CANCELLED", pending, reason="day_rollover")
                pending = None
            reversal = None
            trading_day, closed_today = day, D(0)

        if pending and (i > pending.expires or closed_today <= -day_stop):
            emit(bar, "CANCELLED", pending, reason="expired_or_daily_stop")
            pending = None
        just_filled = False
        if pending:
            if bar.low <= pending.entry <= bar.high:
                active, pending, just_filled = pending, None, True
                emit(bar, "FILLED", active, price=active.entry)
            elif (pending.side == 1 and bar.high < pending.entry
                  or pending.side == -1 and bar.low > pending.entry):
                emit(bar, "CANCELLED", pending, reason="entry_gapped_through")
                pending = None
        if active:
            plan = active
            stop_hit = bar.low <= plan.stop if plan.side == 1 else bar.high >= plan.stop
            target_hit = bar.high >= plan.target if plan.side == 1 else bar.low <= plan.target
            if stop_hit or (target_hit and not just_filled):
                if stop_hit:
                    # Gap through a previously held stop uses the worse opening price.
                    fn = min if plan.side == 1 else max
                    price = plan.stop if just_filled else fn(plan.stop, bar.open)
                    reason = "stop_first" if target_hit else "stop"
                else:
                    price, reason = plan.target, "target"
                net = spec.pnl(plan.side * (price - plan.entry), plan.lots)
                net -= spec.cost_per_lot * plan.lots
                closed_today += net
                results.append((net, net / plan.initial_risk))
                emit(bar, "CLOSED", plan, price=price, net=net,
                     realized_r=net / plan.initial_risk, reason=reason)
                active = None

        if len(history) >= 2 and not pending and not active:
            first, middle = history
            if reversal and i - reversal[0] > 3:
                reversal = None
            if reversal:
                sweep_index, side, break_level, stop = reversal
                confirmed = side * (middle.close - break_level) > 0
                gap_left, gap_right = ((first.high, bar.low) if side == 1
                                       else (first.low, bar.high))
                if confirmed and side * (gap_right - gap_left) > 0:
                    entry = gap_right
                    distance = side * (entry - stop)
                    if distance > 0:
                        risk_one = spec.pnl(distance, D(1)) + spec.cost_per_lot
                        headroom = max(D(0), day_stop + closed_today)
                        lots = min(risk_budget / risk_one, headroom / risk_one, spec.max_lot)
                        lots = (lots // spec.lot_step) * spec.lot_step
                        plan = Plan(f"{symbol}:v0:{bar.at.isoformat()}:{side}", side,
                                    entry, stop, entry + side * distance * 2,
                                    lots, risk_one * lots, i + 3)
                        if plan.target <= 0:
                            emit(bar, "BLOCKED", plan, reason="invalid_target")
                        elif mode == "OFF" or lots < spec.min_lot:
                            reason = "mode_off" if mode == "OFF" else "risk_or_minimum_lot"
                            emit(bar, "BLOCKED", plan, reason=reason)
                        else:
                            emit(bar, "SIGNAL", plan, reason=f"sweep_bar_{sweep_index}")
                            if mode == "AUTO_DEMO":
                                pending = plan
                                emit(bar, "PENDING", plan)
                    reversal = None
            if not pending:
                prior_low = min(c.low for c in history)
                prior_high = max(c.high for c in history)
                swept_low = bar.low < prior_low < bar.close
                swept_high = bar.high > prior_high > bar.close
                if swept_low != swept_high:
                    reversal = ((i, 1, prior_high, bar.low) if swept_low
                                else (i, -1, prior_low, bar.high))
        history = ([*history, bar])[-2:]

    if history and pending:
        emit(history[-1], "CANCELLED", pending, reason="end_of_data")
    if history and active:
        emit(history[-1], "OPEN_AT_END", active, reason="excluded_from_closed_trade_statistics")
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    inputs = p.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--fixture", action="store_true")
    inputs.add_argument("--csv", type=Path)
    p.add_argument("--mode", choices=("OFF", "SIGNAL", "AUTO_DEMO"), default="OFF")
    p.add_argument("--symbol", default="TEST")
    p.add_argument("--journal", type=Path, required=True)
    p.add_argument("--news", type=Path, help="As-of calendar CSV for journal analysis")
    p.add_argument("--news-currency", action="append", default=[],
                   help="Currency exposure for this symbol, for example USD")
    p.add_argument("--news-window", type=int, default=5, help="Minutes either side for tagging")
    settings = {"tick": "1", "tick_value": "1", "lot_step": "0.1", "min_lot": "0.1",
                "max_lot": "1", "fee_per_lot": "0.10", "friction_ticks": "1",
                "risk_budget": "20", "day_stop": "50"}
    for name in settings:
        p.add_argument("--" + name.replace("_", "-"), type=D)
    args = p.parse_args()
    values = {}
    for name, example in settings.items():
        value = getattr(args, name)
        if value is None and args.fixture:
            value = D(example)
        if (value is None or not value.is_finite() or value < 0
                or (value == 0 and name not in {"fee_per_lot", "friction_ticks"})):
            p.error(f"Provide a valid --{name.replace('_', '-')}")
        values[name] = value
    risk_budget = values.pop("risk_budget")
    day_stop = values.pop("day_stop")
    spec = Spec(**values)
    if spec.min_lot > spec.max_lot or spec.min_lot % spec.lot_step:
        p.error("Invalid lot limits or lot step")
    if args.csv and args.csv.resolve() == args.journal.resolve():
        p.error("Input and journal must be different paths")
    if args.csv and args.symbol == "TEST":
        p.error("Provide --symbol for CSV replay")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}", args.symbol):
        p.error("Invalid symbol")
    if not 0 <= args.news_window <= 1440:
        p.error("--news-window must be between 0 and 1440")
    currencies = set(args.news_currency)
    if args.news and (not currencies or any(not re.fullmatch(r"[A-Z]{3}", c) for c in currencies)):
        p.error("--news requires a valid --news-currency, for example USD")
    try:
        calendar = Calendar(args.news) if args.news else None
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as exc:
        p.error(f"Cannot read calendar: {exc}")
    fields = ("time", "symbol", "mode", "trade_id", "side", "status", "entry", "stop", "target",
              "lots", "initial_risk", "planned_rr", "price", "net", "realized_r", "reason")
    if calendar:
        fields += ("news_context", "news_event_ids")
    with args.journal.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        def emit(bar, status, plan, **details):
            if calendar:
                details.update(calendar.tags(bar.at, currencies, args.news_window))
            writer.writerow(dict(time=bar.at.astimezone(timezone.utc).isoformat(),
                                 symbol=args.symbol, mode=args.mode, trade_id=plan.key,
                                 side="BUY" if plan.side == 1 else "SELL", status=status,
                                 entry=plan.entry, stop=plan.stop, target=plan.target, lots=plan.lots,
                                 initial_risk=plan.initial_risk,
                                 planned_rr=abs(plan.target - plan.entry) / abs(plan.entry - plan.stop),
                                 **details))

        results = replay(fixture() if args.fixture else read_bars(args.csv), spec,
                         args.symbol, args.mode, risk_budget, day_stop, emit)
    print(f"Closed trades: {len(results)}")
    print(f"Net P&L: {sum((pnl for pnl, _ in results), D(0)):.2f}")
    if results:
        print(f"Expectancy: {sum((r for _, r in results), D(0)) / len(results):.4f} R")


if __name__ == "__main__":
    main()
