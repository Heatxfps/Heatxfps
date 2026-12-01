from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
INK = "#edf2f8"
MUTED = "#a8b7c7"
MINT = "#8ee9b6"
LINE = "#303e4d"


def start_svg(
    width: int, height: int, title: str, description: str, css: str = "", vertical_padding: int = 0
) -> str:
    outer_height = height + 2 * vertical_padding
    animation_style = css.strip("\n")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{outer_height}" viewBox="0 {-vertical_padding} {width} {outer_height}" role="img" aria-labelledby="title description" xml:lang="pt-BR">
  <title id="title">{escape(title)}</title>
  <desc id="description">{escape(description)}</desc>
  <style>
    text {{
      font-family: ui-monospace, "SFMono-Regular", Consolas, "Liberation Mono", monospace;
    }}
{animation_style}
  </style>
"""


def terminal_frame(width: int, height: int, label: str) -> str:
    return f"""  <rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="14.5" fill="#101820"/>
  <path d="M15 .5H{width - 15}A14.5 14.5 0 0 1 {width - .5} 15V38.5H.5V15A14.5 14.5 0 0 1 15 .5Z" fill="#17222e"/>
  <path d="M1 38.5H{width - 1}" stroke="{LINE}"/>
  <rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="14.5" fill="none" stroke="{LINE}"/>
  <g aria-hidden="true">
    <circle cx="20" cy="19.5" r="3.25" fill="{MINT}"/>
    <circle cx="32" cy="19.5" r="3.25" fill="#56687a"/>
    <circle cx="44" cy="19.5" r="3.25" fill="#56687a"/>
  </g>
  <text x="60" y="24" fill="{MUTED}" font-size="12">{escape(label)}</text>
"""


def save_svg(name: str, content: str) -> Path:
    ASSETS.mkdir(exist_ok=True)
    path = ASSETS / name
    path.write_text(content + "</svg>\n", encoding="utf-8", newline="\n")
    return path
