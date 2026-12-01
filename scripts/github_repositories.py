import json
import re
from itertools import count
from urllib.error import HTTPError
from urllib.request import Request, urlopen

REPOSITORY_NAME = re.compile(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+")


def github_response(path: str):
    request = Request(
        f"https://api.github.com{path}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "Profile-README"},
    )
    return urlopen(request, timeout=18)


def is_public(repository: dict) -> bool:
    return repository["visibility"] == "public" and not repository.get("disabled")


def fetch_repository_data(name: str, suffix: str = "") -> dict | None:
    if not REPOSITORY_NAME.fullmatch(name):
        raise ValueError(f"Repositório inválido: {name!r}")
    try:
        with github_response(f"/repos/{name}{suffix}") as response:
            data = json.load(response)
    except HTTPError as error:
        # Missing and private repositories both return 404 to public requests.
        if error.code in (404, 410):
            return None
        raise
    if not isinstance(data, dict):
        raise ValueError(f"O GitHub retornou dados inesperados para {name}.")
    return data


def fetch_public_repository(name: str) -> dict | None:
    repository = fetch_repository_data(name)
    return repository if repository is not None and is_public(repository) else None


def list_repository_languages(name: str) -> set[str]:
    return set(fetch_repository_data(name, "/languages") or {})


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
