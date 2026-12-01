import json
from datetime import date, timedelta

from svg_components import INK, MINT, MUTED, ROOT, save_svg, start_svg, terminal_frame

WIDTH = 760
HEIGHT = 246
GRID_X = 53
GRID_Y = 126
PITCH = 13
CELL = 9.5
LEVEL_COLORS = ("#263442", "#255244", "#328266", "#43b78a", "#8ee9b6")
MONTHS = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")

ANIMATION = """
    @media (prefers-reduced-motion: no-preference) {
      .day { animation: show-day 235ms cubic-bezier(.19, .52, .37, 1) var(--delay) both; }
    }
    @keyframes show-day {
      from { opacity: 0; transform: translateY(-5px); }
      to { opacity: 1; transform: translateY(0); }
    }"""


def render_grid(days: list[dict]) -> str:
    first = date.fromisoformat(days[0]["date"])
    sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    labels = []
    cells = []
    last_label = -4
    for day in days:
        current = date.fromisoformat(day["date"])
        column, row = divmod((current - sunday).days, 7)
        x = GRID_X + column * PITCH
        y = GRID_Y + row * PITCH
        if current.day == 1 and last_label + 3 <= column <= 50:
            labels.append(f'<text x="{x}" y="116">{MONTHS[current.month - 1]}</text>')
            last_label = column

        count = day["count"]
        label = "contribuição" if count == 1 else "contribuições"
        day_label = current.strftime("%d/%m/%Y")
        color = LEVEL_COLORS[day["level"]]
        delay = 50 + column * 15 + row * 21
        cells.append(
            f'  <rect class="day" style="--delay:{delay}ms" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.4" fill="{color}">'
            f"<title>{day_label} · {count} {label}</title></rect>"
        )

    for row, weekday in ((1, "seg"), (3, "qua"), (5, "sex")):
        labels.append(f'<text x="24" y="{GRID_Y + row * PITCH + 8}">{weekday}</text>')

    return (
        f'  <g fill="{MUTED}" font-size="10.5" aria-hidden="true">\n    '
        + "\n    ".join(labels)
        + "\n  </g>\n"
        + "\n".join(cells)
        + "\n"
    )


def main() -> None:
    data = json.loads((ROOT / "data" / "contributions.json").read_text(encoding="utf-8"))
    total = f"{data['total']:,}".replace(",", ".")
    active_days = data["active_days"]
    active_label = "1 dia ativo" if active_days == 1 else f"{active_days} dias ativos"
    contributions_label = "contribuição" if data["total"] == 1 else "contribuições"
    start = date.fromisoformat(data["start"]).strftime("%d/%m/%Y")
    end = date.fromisoformat(data["end"]).strftime("%d/%m/%Y")

    svg = start_svg(
        WIDTH,
        HEIGHT,
        "Calendário de contribuições",
        f"{total} {contributions_label} em {active_label}, de {start} a {end}.",
        ANIMATION,
    )
    svg += terminal_frame(WIDTH, HEIGHT, "heatxfps@github:~$ ./contribuicoes")
    svg += f"""  <text x="23" y="71" fill="{INK}" font-size="25" font-weight="700">Contribuições</text>
  <text x="24" y="90" fill="{MUTED}" font-size="12">Últimos 12 meses</text>
  <text x="738" y="71" fill="{MINT}" font-size="27" font-weight="700" text-anchor="end">{total}</text>
  <text x="738" y="90" fill="{MUTED}" font-size="12" text-anchor="end">em {active_label}</text>
"""
    svg += render_grid(data["days"])
    svg += f"""  <text x="24" y="232" fill="{MUTED}" font-size="11">{start} a {end}</text>
  <text x="607" y="232" fill="{MUTED}" font-size="11">Menos</text>
"""
    for index, color in enumerate(LEVEL_COLORS):
        x = 645 + index * PITCH
        svg += f'  <rect x="{x}" y="223.75" width="{CELL}" height="{CELL}" rx="2.4" fill="{color}"/>\n'
    svg += f'  <text x="738" y="232" fill="{MUTED}" font-size="11" text-anchor="end">Mais</text>\n'
    print(save_svg("contrib-heatmap.svg", svg))


if __name__ == "__main__":
    main()
