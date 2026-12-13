# Unified Smart Money Concept

Research tools for testing SMC and ICT sniper scalping setups on historical data.

- [Take 1: Source review and replay design](docs/SMC_ICT_Take_1.docx)
- [Take 2: Trading tools, macro calendar, and data architecture](docs/TAKE_2.md)
- [Obsidian playbook](vault/Home.md)
- [USD macro calendar snapshot](data/us_macro_snapshot_2026-12-13.csv)

```sh
python3 take1_workflow.py --fixture --mode AUTO_DEMO --journal journal.csv
```

Replay requires Python 3.10 or later and a system time-zone database. Use a new journal filename for each run.
