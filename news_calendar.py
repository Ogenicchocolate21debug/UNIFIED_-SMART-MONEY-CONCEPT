"""Read timestamped macro calendar snapshots and tag offline trade events."""

import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


def parse_time(value):
    result = datetime.fromisoformat(value.removesuffix("Z") + "+00:00"
                                    if value.endswith("Z") else value)
    if result.utcoffset() is None:
        raise ValueError("Calendar and report timestamps require an offset")
    return result.astimezone(timezone.utc)


@dataclass(frozen=True)
class Event:
    event_id: str
    title: str
    scheduled_at: datetime
    known_at: datetime
    status: str
    currency: str
    source_url: str


class Calendar:
    def __init__(self, path):
        self.revisions = defaultdict(dict)
        with path.open(newline="", encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                event = Event(row["event_id"], row["title"], parse_time(row["scheduled_at"]),
                              parse_time(row["known_at"]), row["status"],
                              row["currency"], row["source_url"])
                if (not event.event_id or not event.title or not event.source_url.startswith("https://")
                        or event.status not in {"scheduled", "cancelled"}
                        or len(event.currency) != 3 or not event.currency.isascii()
                        or not event.currency.isalpha() or not event.currency.isupper()):
                    raise ValueError(f"Invalid calendar event: {event.event_id}")
                revisions = self.revisions[event.event_id]
                if event.known_at in revisions and revisions[event.known_at] != event:
                    raise ValueError(f"Conflicting calendar revision: {event.event_id}")
                revisions[event.known_at] = event
        if not self.revisions:
            raise ValueError("Calendar has no rows")

    def visible(self, at, currencies):
        for revisions in self.revisions.values():
            known = max((stamp for stamp in revisions if stamp <= at), default=None)
            if known is not None:
                event = revisions[known]
                if event.status == "scheduled" and event.currency in currencies:
                    yield event

    def tags(self, at, currencies, window_minutes):
        if not any(stamp <= at for revisions in self.revisions.values() for stamp in revisions):
            return {"news_context": "NO_SNAPSHOT", "news_event_ids": ""}
        window = timedelta(minutes=window_minutes)
        matches = sorted((event for event in self.visible(at, currencies)
                          if abs(event.scheduled_at - at) <= window),
                         key=lambda event: (event.scheduled_at, event.event_id))
        return {
            "news_context": "NEAR_SCHEDULED_EVENT" if matches else "NO_MATCH_IN_SNAPSHOT",
            "news_event_ids": "|".join(event.event_id for event in matches),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calendar", type=Path)
    parser.add_argument("--as-of", required=True, type=parse_time)
    parser.add_argument("--days", type=int, default=35)
    args = parser.parse_args()
    if not 1 <= args.days <= 366:
        parser.error("--days must be between 1 and 366")
    calendar = Calendar(args.calendar)
    currencies = {event.currency for revisions in calendar.revisions.values()
                  for event in revisions.values()}
    events = sorted(calendar.visible(args.as_of, currencies),
                    key=lambda event: (event.scheduled_at, event.event_id))
    bangkok = ZoneInfo("Asia/Bangkok")
    for event in events:
        if args.as_of <= event.scheduled_at < args.as_of + timedelta(days=args.days):
            print(f"{event.scheduled_at.astimezone(bangkok):%Y-%m-%d %H:%M} ICT  "
                  f"{event.currency}  {event.title}  {event.source_url}")


if __name__ == "__main__":
    main()
