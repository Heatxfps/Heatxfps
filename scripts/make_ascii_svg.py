import argparse
from html import escape
from pathlib import Path

from PIL import Image

from svg_components import save_svg, start_svg, terminal_frame

WIDTH = 282
HEIGHT = 276
CHAR_WIDTH = 3.45
ROW_HEIGHT = 4.35
MAX_COLUMNS = 72
MAX_ROWS = 49
RAMP = " .`:-=+*o#%@"

ANIMATION = """
    .cursor { opacity: 0; }
    @media (prefers-reduced-motion: no-preference) {
      .ink {
        transform-box: fill-box;
        animation: type-row 230ms linear var(--delay) both;
      }
      .cursor { animation: follow-row 230ms linear var(--delay) both; }
    }
    @keyframes type-row {
      from { clip-path: inset(-2px 100% -2px 0); }
      to { clip-path: inset(-2px -1px -2px -1px); }
    }
    @keyframes follow-row {
      0% { opacity: 0; transform: translateX(0); }
      10% { opacity: .85; }
      85% { opacity: .85; }
      100% { opacity: 0; transform: translateX(var(--travel)); }
    }"""


def render_rows(photo: Image.Image) -> str:
    scale = min(MAX_COLUMNS * CHAR_WIDTH / photo.width, MAX_ROWS * ROW_HEIGHT / photo.height)
    columns = max(1, round(photo.width * scale / CHAR_WIDTH))
    rows = max(1, round(photo.height * scale / ROW_HEIGHT))
    grid = photo.convert("L").resize((columns, rows), Image.Resampling.LANCZOS)
    origin_x = (WIDTH - columns * CHAR_WIDTH) / 2
    origin_y = (39 + HEIGHT - rows * ROW_HEIGHT) / 2
    markup = []

    for row in range(rows):
        line = "".join(
            RAMP[round((1 - grid.getpixel((column, row)) / 255) ** 1.17 * (len(RAMP) - 1))]
            for column in range(columns)
        ).rstrip()
        glyphs = line.lstrip()
        if not glyphs:
            continue

        x = origin_x + (len(line) - len(glyphs)) * CHAR_WIDTH
        y = origin_y + row * ROW_HEIGHT
        width = len(glyphs) * CHAR_WIDTH
        markup.append(f"""    <g style="--delay:{100 + row * 26}ms">
      <g class="ink">
        <text x="{x:.2f}" y="{y + 4:.2f}" textLength="{width:.2f}" lengthAdjust="spacingAndGlyphs" xml:space="preserve">{escape(glyphs)}</text>
      </g>
      <g transform="translate({x:.2f} {y:.2f})">
        <rect class="cursor" style="--travel:{width:.2f}px" width="2.7" height="4.2" fill="#a8f2c7"/>
      </g>
    </g>""")

    return "\n".join(markup)


def main() -> None:
    parser = argparse.ArgumentParser(description="Converte a foto preparada em um retrato ASCII animado.")
    parser.add_argument("foto_preparada", type=Path)
    args = parser.parse_args()

    with Image.open(args.foto_preparada) as photo:
        rows = render_rows(photo)

    svg = start_svg(
        WIDTH, HEIGHT, "Avatar de PandolfiX", "Retrato monocromático em ASCII.", ANIMATION, vertical_padding=4
    )
    svg += terminal_frame(WIDTH, HEIGHT, "avatar.ascii")
    svg += f"""  <defs>
    <radialGradient id="portrait-light" gradientTransform="translate(.5 .5) scale(.5 .55) translate(-.5 -.5)">
      <stop offset="0" stop-color="#8ee9b6" stop-opacity=".08"/>
      <stop offset="1" stop-color="#8ee9b6" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect x="7" y="40" width="268" height="227" fill="url(#portrait-light)"/>
  <g fill="#c4e6d2" font-size="5.85" aria-hidden="true">
{rows}
  </g>
"""
    print(save_svg("avatar-ascii.svg", svg))


if __name__ == "__main__":
    main()
