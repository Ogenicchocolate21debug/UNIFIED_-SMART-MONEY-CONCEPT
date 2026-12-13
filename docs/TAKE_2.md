# Take 2 | SMC and ICT Sniper Scalping

## Confirmed approach

The owner reads price structure first and uses one setup across instruments, in both directions. The preferred entry is the third step: a liquidity sweep, a first retest that gets rejected, then an entry on the second retest at the marked area.

| Role | Timeframe |
|---|---|
| Directional context | D1, H1 and the owner's `h30` label. Confirm whether `h30` means M30 before mapping it. |
| Primary trades | M15, typically closed within the day or held for several days |
| Fast scalps | M1, with quick entries and exits |

Track the same setup across instruments and compare the two entry timeframes separately. Keep scheduled news as a separate analysis dimension.

See the [strategy playbook](../vault/playbook/Sniper%20Scalping.md) for the entry sequence and journal fields. Take 1's sweep, structure break, and fair value gap sequence remains the offline baseline.

| Reference | Purpose |
|---|---|
| Images 1 and 2 | Identify the official Obsidian Skills and their support for Markdown, Canvas, Bases, and the CLI |
| Image 3 | Identify the dedicated trading repository |
| Annotated trading charts | Pending input for symbol, timeframe, session, setup, and invalidation rules |

## Offline replay

The Python simulator extends Take 1 with point-in-time news snapshots. It tags each journal event and distinguishes `NO_SNAPSHOT` from `NO_MATCH_IN_SNAPSHOT`. The starter file covers selected USD releases.

```sh
python3 news_calendar.py data/us_macro_snapshot_2026-12-13.csv --as-of 2026-12-13T00:30:00Z
python3 take1_workflow.py --fixture --mode AUTO_DEMO --journal journal.csv \
  --news data/us_macro_snapshot_2026-12-13.csv --news-currency USD
```

The calendar displays Bangkok time. Replay uses timezone-aware UTC timestamps and stores the scheduled release time separately from the time each revision became available. Rescheduling or cancellation adds a revision under the same event ID. Source URLs are in the CSV.

The default analysis window spans five minutes before and after a release. Change it with `--news-window`. Repeat `--news-currency` to represent exposure to both currencies in a pair. Journal tags use replay bar timestamps. Tick timestamps are needed to evaluate fill timing at second-level resolution.

| Event | Scheduled time in Bangkok |
|---|---|
| Q3 GDP and Personal Income and Outlays (PCE) | December 23, 2026, 20:30 |
| Employment Situation (including nonfarm payrolls) | January 8, 2027, 20:30 |
| Consumer Price Index (CPI) | January 13, 2027, 20:30 |
| FOMC meeting | January 26–27, 2027. Add the release to replay once its publication time is confirmed. |

[BEA release schedule](https://www.bea.gov/news/schedule) · [BLS employment schedule](https://www.bls.gov/schedule/news_release/empSit.htm) · [BLS CPI schedule](https://www.bls.gov/schedule/news_release/cpi.htm) · [Federal Reserve meeting calendar](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm)

## Proposed demo workflow

1. **TradingView.** Mark market structure and collect annotated chart examples. Once the payload contract and access are defined, use webhooks to receive signals. The Worker should validate the payload, record an idempotency key, and acknowledge it within TradingView's three-second timeout. [TradingView webhook documentation](https://www.tradingview.com/support/solutions/43000529348-how-to-configure-webhook-alerts/)
2. **MT5.** Collect broker price data and map symbols explicitly. Start with XAUUSD, then add BTC, selected USD currency pairs, and the S&P 500 using the broker's instrument names. Export calendar snapshots for backtests because the MT5 Strategy Tester cannot call the Calendar API directly. Convert trade-server timestamps using the offset applicable on the event date. [MQL5 economic calendar](https://www.mql5.com/en/book/advanced/calendar)
3. **News replay.** Keep source and revision history. Report release-window performance separately and group trades by event and entry or exit time relative to release. Use bid and ask ticks to model variable spreads, slippage, and latency when available. The simulator's fixed friction is for smoke tests.
4. **FTMO profile.** Check the rules for the account type, phase, event, and affected instrument. Account for pending order, stop-loss, and take-profit fills within restricted windows. The current draft runs offline. Broker execution and a live-account rule engine remain future work. [FTMO news trading rules](https://ftmo.com/faq/can-i-trade-news/)

## Data architecture

| Component | Responsibility |
|---|---|
| Cloudflare Worker | Validate incoming events, deduplicate submissions, register ingestion runs, and export data for review |
| Cloudflare D1 | Store calendar revisions and replay indexes with run IDs, UTC timestamps, strategy versions, and dataset hashes. Prototype DDL is in `data/schema.sql`. |
| Cloudflare R2 | Store raw price data, calendar snapshots, private charts, and replay artifacts. Reference each file by run ID and hash in a manifest. |
| Notion AC1 | Proposed reference library and link index, primarily for reading |
| Notion AC2 | Proposed review workspace for results and owner decisions linked to D1 IDs |
| Obsidian | Store setup rules, qualifying and rejected examples, hypotheses, and post-trade lessons. Link evidence by trade, run, and event IDs. |

D1 holds structured results, and R2 holds the evidence files. Notion and Obsidian reference those sources through stable IDs. Keep trading account data and private charts in private storage. This stage includes an offline prototype and schema. Verify the Cloudflare bindings and both Notion destinations before writing live records.

## Obsidian playbook

Open `vault/` in Obsidian and start at `Home.md`. Use one note per setup in `playbook/`. Link lessons and counterexamples back to their setups. Use `Playbook.base` to see which setups are collecting evidence and which have been reviewed. Share only the intended vault folder when an agent needs access.

The [official Obsidian Skills](https://github.com/obsidianmd/obsidian-skills) cover Markdown, Bases, and Canvas. The [Obsidian CLI](https://help.obsidian.md/cli) requires a running desktop app. [Obsidian Headless](https://help.obsidian.md/headless) works with configured Obsidian services. The repository's Markdown templates can be opened directly, including on mobile.
