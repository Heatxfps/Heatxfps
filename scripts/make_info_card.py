from svg_components import INK, LINE, MINT, MUTED, save_svg, start_svg, terminal_frame

WIDTH = 470
HEIGHT = 276
ANIMATION = """
    @media (prefers-reduced-motion: no-preference) {
      .reveal { animation: show-line 360ms ease-out var(--delay) both; }
    }
    @keyframes show-line {
      from { opacity: 0; transform: translateY(6px); }
      to { opacity: 1; transform: translateY(0); }
    }"""


def main() -> None:
    svg = start_svg(
        WIDTH,
        HEIGHT,
        "PandolfiX",
        "Apps Android com Kotlin e Jetpack Compose e apps web com TypeScript e React.",
        ANIMATION,
        vertical_padding=4,
    )
    svg += terminal_frame(WIDTH, HEIGHT, "perfil")
    svg += f"""  <text class="reveal" style="--delay:140ms" x="25" y="79" fill="{MINT}" font-size="14">$ whoami</text>
  <text class="reveal" style="--delay:240ms" x="24" y="130" fill="{INK}" font-size="43" font-weight="700">PandolfiX</text>
  <text class="reveal" style="--delay:340ms" x="26" y="158" fill="{MUTED}" font-size="17">Desenvolvo apps Android e web.</text>
  <path d="M25 182.5H445" stroke="{LINE}"/>
  <g class="reveal" style="--delay:460ms" font-size="15">
    <text x="25" y="213" fill="{MINT}">Android</text>
    <text x="124" y="213" fill="{INK}">Kotlin · Jetpack Compose</text>
  </g>
  <g class="reveal" style="--delay:560ms" font-size="15">
    <text x="25" y="245" fill="{MINT}">Web</text>
    <text x="124" y="245" fill="{INK}">TypeScript · React</text>
  </g>
"""
    print(save_svg("info-card.svg", svg))


if __name__ == "__main__":
    main()
