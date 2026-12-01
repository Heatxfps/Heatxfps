import argparse
import json
import os
import re
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit
from urllib.request import Request, urlopen

from github_repositories import github_response
from svg_components import ASSETS, ROOT

FINGERPRINT = ROOT / "data" / "avatar.sha256"
PORTRAIT = ASSETS / "avatar-ascii.svg"
GENERATOR_INPUTS = ("prep_photo.py", "make_ascii_svg.py", "svg_components.py", "requirements-portrait.txt")


def download_avatar(owner: str) -> bytes:
    if not re.fullmatch(r"[a-zA-Z0-9-]+", owner):
        raise ValueError(f"Usuário do GitHub inválido: {owner!r}")
    with github_response(f"/users/{owner}") as response:
        avatar = urlsplit(json.load(response)["avatar_url"])
    query = dict(parse_qsl(avatar.query))
    query["s"] = "512"
    request = Request(
        avatar._replace(query=urlencode(query)).geturl(),
        headers={"Accept": "image/png,image/jpeg,image/webp,*/*;q=0.5", "User-Agent": "Profile-README"},
    )
    with urlopen(request, timeout=20) as response:
        return response.read()


def generator_fingerprint(source: bytes) -> str:
    digest = sha256(sha256(source).digest())
    for filename in GENERATOR_INPUTS:
        text = (ROOT / "scripts" / filename).read_text(encoding="utf-8")
        digest.update(sha256(text.encode("utf-8")).digest())
    return digest.hexdigest()


def stage_avatar(owner: str, staging: Path) -> bool:
    source = download_avatar(owner)
    current = generator_fingerprint(source)
    previous = FINGERPRINT.read_text(encoding="ascii").strip() if FINGERPRINT.is_file() else ""
    if current == previous and PORTRAIT.is_file():
        return False

    staging.mkdir(parents=True, exist_ok=True)
    (staging / "original").write_bytes(source)
    (staging / "avatar.sha256").write_text(current + "\n", encoding="ascii")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Confere se o retrato precisa ser atualizado.")
    parser.add_argument("usuario")
    parser.add_argument("temporario", type=Path)
    args = parser.parse_args()

    changed = stage_avatar(args.usuario, args.temporario)
    print("Retrato precisa ser atualizado." if changed else "Retrato já está atualizado.")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with Path(output).open("a", encoding="utf-8") as handle:
            handle.write(f"changed={str(changed).lower()}\n")


if __name__ == "__main__":
    main()
