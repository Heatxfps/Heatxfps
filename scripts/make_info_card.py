import argparse
import json
from hashlib import sha256
from html import escape
from urllib.error import HTTPError
from urllib.parse import urlencode

from github_repositories import REPOSITORY_NAME, github_pages, list_public_repositories
from svg_components import ASSETS, INK, LINE, MINT, MUTED, ROOT, save_svg, start_svg, terminal_frame

WIDTH = 470
HEIGHT = 276
TAGLINE = ("Connecting ideas. Architecting systems.", "Building possibilities.")
README = ROOT / "README.md"
ACTIVITY = ROOT / "data" / "project-activity.json"
FEATURED = ROOT / "data" / "featured-projects.json"
PROFILE_START = "<!-- profile-card:start -->"
PROFILE_END = "<!-- profile-card:end -->"
ANIMATION = """
    @media (prefers-reduced-motion: no-preference) {
      .reveal { animation: show-line 360ms ease-out var(--delay) both; }
    }
    @keyframes show-line {
      from { opacity: 0; transform: translateY(6px); }
      to { opacity: 1; transform: translateY(0); }
    }"""


def latest_authored_commit(repository: str, login: str, after: str) -> str:
    if not REPOSITORY_NAME.fullmatch(repository):
        raise ValueError(f"O GitHub retornou um nome de repositório inválido: {repository!r}")
    path = f"/repos/{repository}/commits"
    if after:
        path += "?" + urlencode({"since": after})

    latest = ""
    try:
        for entry in github_pages(path):
            author = (entry.get("author") or {}).get("login", "")
            if author.casefold() == login:
                timestamp = entry["commit"]["author"]["date"]
                if timestamp > after:
                    latest = max(latest, timestamp)
    except HTTPError as error:
        if error.code not in (404, 409, 410):
            raise
        return ""
    return latest


def latest_public_project(owner: str) -> tuple[dict | None, dict[str, str]]:
    login = owner.casefold()
    repositories = {
        str(repository["id"]): repository
        for repository in list_public_repositories(owner)
    }

    # Keep the last confirmed push when it ages out of GitHub's activity feed.
    previous = json.loads(ACTIVITY.read_text(encoding="utf-8")) if ACTIVITY.is_file() else {}
    activity = {repo_id: stamp for repo_id, stamp in previous.items() if repo_id in repositories}
    for event in github_pages(f"/users/{owner}/events/public"):
        if event["type"] != "PushEvent" or event["actor"]["login"].casefold() != login:
            continue
        repo_id = str(event["repo"]["id"])
        timestamp = event["created_at"]
        if repo_id in repositories and timestamp > activity.get(repo_id, ""):
            activity[repo_id] = timestamp

    # The public event feed can lag behind commits that are already visible.
    newest = max(activity.values(), default="")
    candidates = sorted(repositories.items(), key=lambda item: item[1].get("pushed_at") or "", reverse=True)
    for repo_id, repository in candidates:
        if (repository.get("pushed_at") or "") <= newest:
            break
        timestamp = latest_authored_commit(repository["full_name"], login, newest)
        if timestamp:
            activity[repo_id] = timestamp
            newest = timestamp

    latest = max(activity, key=lambda repo_id: (activity[repo_id], repo_id), default=None)
    return repositories.get(latest), activity


def project_title(repository: dict) -> str:
    config = json.loads(FEATURED.read_text(encoding="utf-8"))
    featured = config if isinstance(config, list) else config["featured"]
    name = repository["full_name"].casefold()
    for project in featured:
        if project.get("id") == repository["id"] or (
            "id" not in project and project["repository"].casefold() == name
        ):
            return project["title"]
    return repository["name"]


def render_readme(readme: str, project: str, repository: str | None, image_name: str) -> str:
    before, start, rest = readme.partition(PROFILE_START)
    _, end, after = rest.partition(PROFILE_END)
    if not start or not end or readme.count(PROFILE_START) != 1 or readme.count(PROFILE_END) != 1:
        raise ValueError("O README precisa ter um único bloco para a ficha PandolfiX.")

    alt = escape(f"PandolfiX. {' '.join(TAGLINE)} Agora, {project}.", quote=True)
    image = f'<img src="./assets/{image_name}" width="{WIDTH}" alt="{alt}">'
    if repository:
        if not REPOSITORY_NAME.fullmatch(repository):
            raise ValueError(f"O GitHub retornou um nome de repositório inválido: {repository!r}")
        tooltip = escape(f"Abrir {project} no GitHub", quote=True)
        image = f'<a href="https://github.com/{repository}" title="{tooltip}">{image}</a>'
    return f"{before}{start}\n  {image}\n  {end}{after}"


def render_card(project: str, linked: bool) -> str:
    visible_project = project if len(project) <= 42 else project[:41].rstrip() + "…"
    project_color = MINT if linked else INK
    underline = ' text-decoration="underline"' if linked else ""
    svg = start_svg(
        WIDTH,
        HEIGHT,
        "PandolfiX",
        f"{' '.join(TAGLINE)} Agora, {project}.",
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
    <text x="31" y="238" fill="{project_color}" font-size="16"{underline}>{escape(visible_project)}</text>
  </g>
"""
    return svg


def main() -> None:
    parser = argparse.ArgumentParser(description="Atualiza a ficha com o projeto público da atividade mais recente.")
    parser.add_argument("usuario", nargs="?", default="Heatxfps")
    args = parser.parse_args()

    repository, activity = latest_public_project(args.usuario)
    project = project_title(repository) if repository else "Nenhum envio público registrado"
    destination = repository["full_name"] if repository else None
    card = render_card(project, linked=destination is not None)
    # A different image URL keeps older cached artwork paired with its original link.
    revision = sha256(card.encode("utf-8")).hexdigest()[:16]
    image_name = f"profile/info-card-{revision}.svg"
    readme = render_readme(README.read_text(encoding="utf-8"), project, destination, image_name)

    (ASSETS / "profile").mkdir(parents=True, exist_ok=True)
    save_svg(image_name, card)
    save_svg("info-card.svg", card)
    ACTIVITY.write_text(json.dumps(activity, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    README.write_text(readme, encoding="utf-8", newline="\n")
    print(f"Projeto no AGORA: {project}")


if __name__ == "__main__":
    main()
