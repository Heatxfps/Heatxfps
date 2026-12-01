import argparse
import json
import re
import time
from collections import Counter
from datetime import UTC, date, datetime
from html.parser import HTMLParser
from itertools import groupby
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from svg_components import ROOT

COUNT_PATTERN = re.compile(r"^(No|[0-9,]+) contributions?\b", re.IGNORECASE)
OUTPUT = ROOT / "data" / "contributions.json"


class CalendarFragment(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.cells: dict[str, tuple[date, int]] = {}
        self.tooltips: dict[str, str] = {}
        self.active_tooltip: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        classes = (values.get("class") or "").split()
        if tag == "td" and "ContributionCalendar-day" in classes and values.get("data-date"):
            cell_id = values["id"]
            if not cell_id or cell_id in self.cells:
                raise ValueError("O GitHub retornou uma célula inválida ou duplicada.")
            self.cells[cell_id] = (date.fromisoformat(values["data-date"]), int(values["data-level"]))
        if tag == "tool-tip":
            cell_id = values.get("for") or ""
            if cell_id.startswith("contribution-day-component-"):
                self.active_tooltip = cell_id
                self.tooltips[cell_id] = ""

    def handle_data(self, data: str) -> None:
        if self.active_tooltip is not None:
            self.tooltips[self.active_tooltip] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "tool-tip":
            self.active_tooltip = None


def fetch_fragment(user: str) -> str:
    request = Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": f"{user}-profile-readme", "Accept-Language": "en-US,en;q=0.9"},
    )
    for delay in (2, 5, None):
        try:
            with urlopen(request, timeout=20) as response:
                return response.read().decode("utf-8")
        except (URLError, TimeoutError) as error:
            if delay is None or (isinstance(error, HTTPError) and error.code in (404, 410)):
                raise
            time.sleep(delay)


def parse_calendar(fragment: str) -> list[dict]:
    calendar = CalendarFragment()
    calendar.feed(fragment)
    calendar.close()
    days = []

    for cell_id, (day, level) in sorted(calendar.cells.items(), key=lambda item: item[1][0]):
        label = COUNT_PATTERN.match(calendar.tooltips.get(cell_id, "").strip())
        if label is None or level not in range(5):
            raise ValueError(f"O GitHub retornou dados inesperados para {day}.")
        value = label.group(1).replace(",", "")
        count = 0 if value.lower() == "no" else int(value)
        if bool(count) != bool(level):
            raise ValueError(f"O total de contribuições não corresponde à intensidade em {day}.")
        days.append({"date": day.isoformat(), "level": level, "count": count})

    if not 365 <= len(days) <= 371:
        raise ValueError(f"O calendário retornou {len(days)} dias em vez de um ano completo.")
    first = date.fromisoformat(days[0]["date"])
    last = date.fromisoformat(days[-1]["date"])
    actual = [date.fromisoformat(day["date"]).toordinal() for day in days]
    if actual != list(range(first.toordinal(), last.toordinal() + 1)):
        raise ValueError("O calendário não é contínuo.")
    return days


def summarize(days: list[dict]) -> dict:
    counts = [day["count"] for day in days]
    monthly_totals = Counter()
    for day in days:
        monthly_totals[day["date"][:7]] += day["count"]

    streaks = [sum(1 for _ in group) for active, group in groupby(counts, bool) if active]
    # A day with zero contributions may still be in progress when the snapshot is taken.
    current_days = counts if counts[-1] else counts[:-1]
    current = 0
    for count in reversed(current_days):
        if count == 0:
            break
        current += 1

    return {
        "start": days[0]["date"],
        "end": days[-1]["date"],
        "total": sum(counts),
        "active_days": sum(count > 0 for count in counts),
        "current_streak": current,
        "longest_streak": max(streaks, default=0),
        "best_day": max(days, key=lambda day: day["count"]) if any(counts) else None,
        "monthly_totals": dict(monthly_totals),
        "days": days,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Coleta o calendário visível no perfil público.")
    parser.add_argument("usuario")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z\d-]{1,39}", args.usuario, flags=re.ASCII):
        parser.error("Informe um nome de usuário do GitHub.")

    days = parse_calendar(fetch_fragment(args.usuario))
    last = date.fromisoformat(days[-1]["date"])
    if abs((datetime.now(UTC).date() - last).days) > 2:
        raise ValueError(f"O último dia retornado pelo GitHub está desatualizado ({last}).")

    calendar = summarize(days)
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(calendar, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{calendar['total']} contribuições de {calendar['start']} a {calendar['end']}.")


if __name__ == "__main__":
    main()
