import argparse
from html import escape

from github_repositories import list_public_repositories, list_repository_languages
from svg_components import INK, LINE, MINT, MUTED, save_svg, start_svg, terminal_frame

WIDTH = 470
MIN_HEIGHT = 276
PADDING = 25
GRID_TOP = 189
ROW_HEIGHT = 26
GAP = 8
TAGLINE = ("Connecting ideas. Architecting systems.", "Building possibilities.")
ANIMATION = """
    @media (prefers-reduced-motion: no-preference) {
      .reveal { animation: show-line 360ms ease-out var(--delay) both; }
    }
    @keyframes show-line {
      from { opacity: 0; transform: translateY(6px); }
      to { opacity: 1; transform: translateY(0); }
    }"""


def collect_languages(owner: str) -> list[str]:
    languages = set()
    for repository in list_public_repositories(owner):
        languages.update(list_repository_languages(repository["full_name"]))
    return sorted(languages, key=str.casefold)


def render_languages(languages: list[str]) -> tuple[str, int]:
    if not languages:
        return f'    <text x="25" y="211" fill="{MUTED}" font-size="14">Nenhuma linguagem detectada.</text>\n', MIN_HEIGHT

    available = WIDTH - 2 * PADDING
    label_width = max(120, max(len(language) * 9 + 20 for language in languages))
    columns = max(1, (available + GAP) // (label_width + GAP))
    cell_width = (available - (columns - 1) * GAP) // columns
    labels = []
    for index, language in enumerate(languages):
        row, column = divmod(index, columns)
        x = PADDING + column * (cell_width + GAP)
        y = GRID_TOP + row * ROW_HEIGHT
        labels.append(
            f'    <rect x="{x}" y="{y}" width="{cell_width}" height="23" rx="5" fill="#14241f" stroke="#31483f"/>\n'
            f'    <text x="{x + 10}" y="{y + 16}" fill="{MINT}" font-size="14">{escape(language)}</text>\n'
        )
    rows = (len(languages) + columns - 1) // columns
    return "".join(labels), max(MIN_HEIGHT, GRID_TOP + rows * ROW_HEIGHT + 8)


def render_card(languages: list[str]) -> str:
    labels, height = render_languages(languages)
    description = ", ".join(languages) if languages else "Nenhuma linguagem detectada"
    svg = start_svg(
        WIDTH,
        height,
        "PandolfiX",
        f"{' '.join(TAGLINE)} Linguagens dos repositórios públicos: {description}.",
        ANIMATION,
        vertical_padding=4,
    )
    svg += terminal_frame(WIDTH, height, "perfil")
    svg += f"""  <text class="reveal" style="--delay:140ms" x="25" y="64" fill="{MINT}" font-size="14">$ whoami</text>
  <text class="reveal" style="--delay:240ms" x="24" y="107" fill="{INK}" font-size="43" font-weight="700">PandolfiX</text>
  <text class="reveal" style="--delay:340ms" fill="{MUTED}" font-size="15" xml:lang="en">
    <tspan x="26" y="130">{escape(TAGLINE[0])}</tspan>
    <tspan x="26" y="148">{escape(TAGLINE[1])}</tspan>
  </text>
  <path d="M25 161.5H445" stroke="{LINE}"/>
  <g class="reveal" style="--delay:460ms">
    <text x="25" y="179" fill="{MUTED}" font-size="13">Linguagens dos repositórios públicos</text>
{labels}  </g>
"""
    return svg


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera a ficha com as linguagens detectadas pelo GitHub.")
    parser.add_argument("usuario", nargs="?", default="Heatxfps")
    args = parser.parse_args()
    languages = collect_languages(args.usuario)
    save_svg("info-card.svg", render_card(languages))
    print(f"Linguagens na ficha: {', '.join(languages) if languages else 'nenhuma'}")


if __name__ == "__main__":
    main()
