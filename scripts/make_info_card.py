from html import escape

from svg_components import INK, LINE, MINT, MUTED, save_svg, start_svg, terminal_frame

WIDTH = 470
HEIGHT = 276
TAGLINE = ("Connecting ideas. Architecting systems.", "Building possibilities.")
NOW = "Agenda online para a Barbearia Roque."
ANIMATION = """
    @media (prefers-reduced-motion: no-preference) {
      .reveal { animation: show-line 360ms ease-out var(--delay) both; }
    }
    @keyframes show-line {
      from { opacity: 0; transform: translateY(6px); }
      to { opacity: 1; transform: translateY(0); }
    }"""


def render_card() -> str:
    svg = start_svg(
        WIDTH,
        HEIGHT,
        "PandolfiX",
        f"{' '.join(TAGLINE)} Agora, {NOW}",
        ANIMATION,
        vertical_padding=4,
    )
    svg += terminal_frame(WIDTH, HEIGHT, "")
    svg += f"""  <text class="reveal" style="--delay:120ms" x="29" y="107" fill="{INK}" font-size="51" font-weight="700">PandolfiX</text>
  <text class="reveal" style="--delay:220ms" fill="{MUTED}" font-size="16" xml:lang="en">
    <tspan x="31" y="139">{escape(TAGLINE[0])}</tspan>
    <tspan x="31" y="161">{escape(TAGLINE[1])}</tspan>
  </text>
  <path d="M30 183.5H440" stroke="{LINE}"/>
  <g class="reveal" style="--delay:380ms">
    <text x="31" y="210" fill="{MINT}" font-size="13" font-weight="700" letter-spacing="1.4">AGORA</text>
    <text x="31" y="238" fill="{INK}" font-size="16">{escape(NOW)}</text>
  </g>
"""
    return svg


def main() -> None:
    print(save_svg("info-card.svg", render_card()))


if __name__ == "__main__":
    main()
