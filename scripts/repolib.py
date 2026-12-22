"""What the build scripts share: reading repo.toml and apps/*.toml, deciding what to rebuild, and the text of the files clients read."""
import base64
import html
import json
import subprocess
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_KEYS = ("id", "name", "summary", "source", "commit", "manifest")


class RepoError(Exception):
    pass


def load_repo(root=ROOT):
    data = tomllib.loads((root / "repo.toml").read_text())["repo"]
    for key in ("name", "title", "url", "homepage", "branch", "runtime_repo"):
        if not isinstance(data.get(key), str) or not data[key]:
            raise RepoError(f"repo.toml: [repo] {key} must be a non-empty string")
    if data["url"].endswith("/"):
        raise RepoError("repo.toml: [repo] url must not end with a slash")
    return data


def load_apps(root=ROOT):
    apps = []
    for path in sorted((root / "apps").glob("*.toml")):
        app = tomllib.loads(path.read_text())
        for key in APP_KEYS:
            if not isinstance(app.get(key), str) or not app[key]:
                raise RepoError(f"{path.name}: {key} must be a non-empty string")
        if len(app["commit"]) != 40 or any(c not in "0123456789abcdef" for c in app["commit"]):
            raise RepoError(f"{path.name}: commit must be a full 40-character hash (the build is pinned to it)")
        apps.append(app)
    ids = [app["id"] for app in apps]
    if len(ids) != len(set(ids)):
        raise RepoError("two files in apps/ have the same id")
    return apps


def to_build(apps, built):
    """The apps whose pinned commit differs from what the published repository was built from. `built` maps app id to commit."""
    return [app for app in apps if built.get(app["id"]) != app["commit"]]


def encode_key(public_key_file):
    """The text GPGKey= takes: the public key, not armored, as one base64 line."""
    binary = subprocess.run(["gpg", "--batch", "--dearmor", "--output", "-", str(public_key_file)],
                            check=True, capture_output=True).stdout
    return base64.b64encode(binary).decode()


def flatpakrepo(repo, key=""):
    lines = ["[Flatpak Repo]", f"Title={repo['title']}", f"Url={repo['url']}/repo/", f"Homepage={repo['homepage']}",
             "Comment=Applications for Ersa Compute Platform", f"DefaultBranch={repo['branch']}"]
    if key:
        lines.append(f"GPGKey={key}")
    return "\n".join(lines) + "\n"


def flatpakref(repo, app, key=""):
    lines = ["[Flatpak Ref]", f"Title={app['name']}", f"Name={app['id']}", f"Branch={repo['branch']}", "IsRuntime=false",
             f"Url={repo['url']}/repo/", f"SuggestRemoteName={repo['name']}", f"Homepage={repo['homepage']}",
             f"RuntimeRepo={repo['runtime_repo']}"]
    if key:
        lines.append(f"GPGKey={key}")
    return "\n".join(lines) + "\n"


def index_page(repo, apps, signed):
    rows = "".join(f"<li><a href=\"{html.escape(app['id'])}.flatpakref\">{html.escape(app['name'])}</a> "
                   f"({html.escape(app['id'])}): {html.escape(app['summary'])}</li>" for app in apps)
    if signed:
        add = f"flatpak remote-add --if-not-exists {repo['name']} {repo['url']}/{repo['name']}.flatpakrepo"
        warning = ""
    else:
        add = f"flatpak remote-add --if-not-exists --no-gpg-verify {repo['name']} {repo['url']}/repo/"
        warning = "<p><strong>This repository is not signed yet.</strong> Do not add it on a computer you care about.</p>"
    return (f"<!doctype html><meta charset=\"utf-8\"><title>{html.escape(repo['title'])}</title>"
            f"<h1>{html.escape(repo['title'])}</h1>{warning}<p>Add the repository:</p><pre>{html.escape(add)}</pre>"
            f"<p>Applications:</p><ul>{rows}</ul>\n")


def built_json(apps):
    return json.dumps({app["id"]: app["commit"] for app in apps}, indent=2, sort_keys=True) + "\n"
