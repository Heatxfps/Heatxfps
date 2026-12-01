import argparse
from html import escape
from itertools import groupby
from pathlib import Path

from PIL import Image, ImageFilter

from svg_components import save_svg, start_svg, terminal_frame

WIDTH = 282
HEIGHT = 276
CHAR_WIDTH = 3
ROW_HEIGHT = 3.58
FONT_SIZE = 5.25
RAMP = ".'-:;+*ox#%@"
SHADES = ("#465e5a", "#638679", "#80a99a", "#a0c4b5", "#c1ddce", "#e6f4ec")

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


def prepared_image(photo: Image.Image) -> Image.Image:
    if "A" in photo.getbands() or "transparency" in photo.info:
        return photo.convert("RGBA")
    # Earlier versions prepared grayscale images on a white background.
    gray = photo.convert("L")
    alpha = gray.point(lambda value: min(255, (255 - value) * 8))
    return Image.merge("RGBA", (gray, gray, gray, alpha))


def ascii_cell(value: int, alpha: int) -> tuple[str, int]:
    if alpha < 30:
        return " ", 0
    tone = (value / 255) ** 0.81 * (alpha / 255) ** 0.62
    return RAMP[round(tone * (len(RAMP) - 1))], round(tone * (len(SHADES) - 1))


def render_rows(photo: Image.Image) -> str:
    scale = min(250 / photo.width, 220 / photo.height)
    columns = max(1, round(photo.width * scale / CHAR_WIDTH))
    rows = max(1, round(photo.height * scale / ROW_HEIGHT))
    grid = prepared_image(photo).resize((columns, rows), Image.Resampling.LANCZOS)
    luminance = grid.getchannel("R").filter(ImageFilter.UnsharpMask(radius=0.75, percent=160, threshold=3))
    alpha = grid.getchannel("A")
    origin_x = (WIDTH - columns * CHAR_WIDTH) / 2
    origin_y = (39 + HEIGHT - rows * ROW_HEIGHT) / 2
    markup = []

    for row in range(rows):
        cells = [
            ascii_cell(luminance.getpixel((column, row)), alpha.getpixel((column, row)))
            for column in range(columns)
        ]
        visible = [column for column, (glyph, _) in enumerate(cells) if glyph != " "]
        if not visible:
            continue
        first, last = visible[0], visible[-1] + 1
        glyphs = "".join(
            f'<tspan fill="{SHADES[shade]}">{escape("".join(glyph for glyph, _ in run))}</tspan>'
            for shade, run in groupby(cells[first:last], key=lambda cell: cell[1])
        )

        x = origin_x + first * CHAR_WIDTH
        y = origin_y + row * ROW_HEIGHT
        width = (last - first) * CHAR_WIDTH
        markup.append(f"""    <g style="--delay:{90 + row * 19}ms">
      <g class="ink">
        <text x="{x:.2f}" y="{y + 3.6:.2f}" textLength="{width:.2f}" lengthAdjust="spacingAndGlyphs" xml:space="preserve">{glyphs}</text>
      </g>
      <g transform="translate({x:.2f} {y:.2f})">
        <rect class="cursor" style="--travel:{width:.2f}px" width="2.4" height="3.5" fill="#a8f2c7"/>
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
        WIDTH,
        HEIGHT,
        "Avatar de PandolfiX",
        "Retrato em ASCII do avatar público de PandolfiX.",
        ANIMATION,
        vertical_padding=4,
    )
    svg += terminal_frame(WIDTH, HEIGHT, "avatar.ascii")
    svg += f"""  <g font-size="{FONT_SIZE}" text-rendering="geometricPrecision" aria-hidden="true">
{rows}
  </g>
"""
    print(save_svg("avatar-ascii.svg", svg))


if __name__ == "__main__":
    main()
