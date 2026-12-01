import json
import re
import textwrap
from datetime import datetime
from html import escape
from itertools import count
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from svg_components import ASSETS, INK, LINE, MINT, MUTED, ROOT, save_svg, start_svg

WIDTH = 376
HEIGHT = 145
CARD_DIRECTORY = ASSETS / "projects"
PROJECTS = ROOT / "data" / "featured-projects.json"
README = ROOT / "README.md"
START = "<!-- featured-projects:start -->"
END = "<!-- featured-projects:end -->"
REPOSITORY_NAME = re.compile(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+")
ANIMATION = """
    @media (prefers-reduced-motion: no-preference) {
      .details { animation: show-project 500ms ease-out 110ms both; }
    }
    @keyframes show-project {
      from { opacity: 0; transform: translateY(5px); }
      to { opacity: 1; transform: translateY(0); }
    }"""


def github_response(path: str):
    request = Request(
        f"https://api.github.com{path}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "Profile-README-projects"},
    )
    return urlopen(request, timeout=18)


def is_public(repository: dict) -> bool:
    return repository["visibility"] == "public" and not repository.get("disabled")


def fetch_public_repository(name: str) -> dict | None:
    if not REPOSITORY_NAME.fullmatch(name):
        raise ValueError(f"Repositório inválido: {name!r}")
    try:
        with github_response(f"/repos/{name}") as response:
            repository = json.load(response)
    except HTTPError as error:
        # Missing and private repositories both return 404 to public requests.
        if error.code in (404, 410):
            return None
        raise
    return repository if is_public(repository) else None


def list_public_repositories(owner: str) -> list[dict]:
    if not re.fullmatch(r"[a-zA-Z0-9-]+", owner):
        raise ValueError(f"Usuário do GitHub inválido: {owner!r}")
    repositories = []
    path = f"/users/{owner}/repos?type=owner&sort=created&direction=desc&per_page=100"
    for page in count(1):
        with github_response(f"{path}&page={page}") as response:
            batch = json.load(response)
            has_next_page = 'rel="next"' in response.headers.get("Link", "")
        if not isinstance(batch, list):
            raise ValueError("O GitHub não retornou uma lista de repositórios.")
        repositories.extend(repository for repository in batch if is_public(repository))
        if not has_next_page:
            return repositories


def collect_projects(config: dict) -> list[tuple[dict, str, str]]:
    automatic = config.get("automatic")
    public_repositories = list_public_repositories(automatic["owner"]) if automatic else []
    by_id = {repository["id"]: repository for repository in public_repositories}
    projects = []
    included_ids = set()

    for featured in config["featured"]:
        name = featured["repository"]
        repository = by_id.get(featured.get("id")) or fetch_public_repository(name)
        if repository is None or featured.get("id", repository["id"]) != repository["id"]:
            print(f"Projeto fora dos destaques: {name}")
            continue
        projects.append((repository, featured["title"], featured["description"]))
        included_ids.add(repository["id"])

    if automatic:
        cutoff = datetime.fromisoformat(automatic["created_since"])
        profile = f'{automatic["owner"]}/{automatic["owner"]}'.lower()
        for repository in public_repositories:
            created = datetime.fromisoformat(repository["created_at"])
            if repository["id"] in included_ids or created < cutoff or repository["full_name"].lower() == profile:
                continue
            description = " ".join((repository.get("description") or "").split())
            projects.append((repository, repository["name"], description))
            included_ids.add(repository["id"])

    return projects


def render_card(title: str, description: str, language: str | None, stars: int) -> str:
    details = [language] if language else []
    if stars:
        details.append(f"★ {stars:,}".replace(",", "."))
    metadata = "  ·  ".join(details)
    summary_lines = textwrap.wrap(description, width=39, max_lines=2, placeholder="…")
    title_in_card = title if len(title) <= 24 else title[:23].rstrip() + "…"
    svg = start_svg(WIDTH, HEIGHT, title, description, ANIMATION, vertical_padding=4)
    svg += f"""  <rect x=".5" y=".5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="14.5" fill="#101820" stroke="{LINE}"/>
  <g class="details">
    <rect x="22" y="24" width="8" height="8" rx="2" fill="{MINT}"/>
    <text x="42" y="34" fill="{INK}" font-size="20" font-weight="700">{escape(title_in_card)}</text>
    <path d="M342 32l11-11m-8 0h8v8" fill="none" stroke="{MINT}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
"""
    for index, line in enumerate(summary_lines):
        svg += f'    <text x="22" y="{62 + index * 19}" fill="{MUTED}" font-size="13.5">{escape(line)}</text>\n'
    if metadata:
        svg += f"""    <path d="M22 103.5H354" stroke="{LINE}"/>
    <text x="22" y="127" fill="{MINT}" font-size="12.5" xml:space="preserve">{escape(metadata)}</text>
"""
    return svg + "  </g>\n"


def render_readme(readme: str, links: list[str]) -> str:
    before, marker, rest = readme.partition(START + "\n")
    _, closing, after = rest.partition(END)
    if not marker or not closing or readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError("O README precisa conter um bloco de projetos em destaque.")
    if not links:
        return before + marker + closing + after
    row = "\n".join(f"  {link}" for link in links)
    return before + marker + f'\n### Projetos em destaque\n\n<p align="center">\n{row}\n</p>\n\n' + closing + after


def main() -> None:
    config = json.loads(PROJECTS.read_text(encoding="utf-8"))
    if isinstance(config, list):
        config = {"featured": config}
    markup = README.read_text(encoding="utf-8")
    cards = {}
    links = []

    for repository, title, description in collect_projects(config):
        full_name = repository["full_name"]
        if not REPOSITORY_NAME.fullmatch(full_name):
            raise ValueError(f"O GitHub retornou um nome inválido: {full_name!r}")
        filename = f"project-{full_name.split('/')[1].lower()}.svg"
        if filename in cards:
            raise ValueError(f"Nome de cartão duplicado: {filename}")

        cards[filename] = render_card(title, description, repository["language"], repository["stargazers_count"])
        label = escape(f"{title} · {description}" if description else title, quote=True)
        links.append(
            f'<a href="https://github.com/{full_name}">'
            f'<img src="./assets/projects/{filename}" width="{WIDTH}" alt="{label}"></a>'
        )

    # A failed lookup must leave the last published cards and README intact.
    rendered = render_readme(markup, links)
    CARD_DIRECTORY.mkdir(parents=True, exist_ok=True)
    for filename, svg in cards.items():
        save_svg(f"projects/{filename}", svg)
    for path in CARD_DIRECTORY.glob("project-*.svg"):
        if path.name not in cards:
            path.unlink()
    README.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"Cartões de projetos no README: {len(cards)}")


if __name__ == "__main__":
    main()
