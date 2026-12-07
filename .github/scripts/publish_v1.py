"""Publish the verified Windows build and guide using the runner's GitHub CLI."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess


TAG = "v1.1.1"
TITLE = "Aurora Terraforming Planner v1.1.1"
NOTES = """Plan Aurora 4X terraforming offline on Windows x64. The Final terrain card now explains why selection is unavailable and what to do next. When a terrain is available, select it to see its environmental requirements and gas orders.

Extract the Windows ZIP and launch `AuroraTerraforming.exe`. Choose **Try an example** to plan for Morrow, or open your local Aurora save. The illustrated PDF guide is bundled with the app and available as a separate download.
"""
ASSET_NAMES = (
    f"Aurora-Terraforming-Planner-{TAG}-Windows-x64.zip",
    f"Aurora-Terraforming-Planner-{TAG}-User-Guide.pdf",
)


def release_checksums(folder):
    expected = {}
    for line in (folder / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines():
        digest, name = line.split("  ", 1)
        if name not in ASSET_NAMES:
            continue
        if name in expected or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError(f"Invalid release checksum for {name}")
        expected[name] = digest
    if expected.keys() != set(ASSET_NAMES):
        raise ValueError(f"The checksum file must include both {TAG} downloads")
    return expected


def gh(*args):
    return subprocess.run(["gh", *args], check=True, stdout=subprocess.PIPE).stdout


def api(endpoint, *options):
    return json.loads(gh("api", endpoint, *options))


def publish():
    repo = os.environ["GITHUB_REPOSITORY"]
    commit = os.environ["GITHUB_SHA"]
    base = f"repos/{repo}"
    folder = Path("downloads")
    checksums = release_checksums(folder)
    for name, expected in checksums.items():
        if sha256((folder / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Local checksum mismatch for {name}")

    pages = api(f"{base}/releases?per_page=100", "--paginate", "--slurp")
    releases = [entry for page in pages for entry in page if entry["tag_name"] == TAG]
    if len(releases) > 1:
        raise ValueError(f"Multiple releases use {TAG}")

    if releases:
        release = releases[0]
        if release["draft"] and (release["name"] != TITLE or release["body"].strip() != NOTES.strip()):
            raise ValueError(f"An existing draft for {TAG} has different release information")
    else:
        # A pre-existing tag at another commit belongs to a different release.
        refs = api(f"{base}/git/matching-refs/tags/{TAG}")
        if any(ref["ref"] == f"refs/tags/{TAG}" for ref in refs):
            tag_commit = api(f"{base}/commits/{TAG}")["sha"]
            if tag_commit != commit:
                raise ValueError(f"The existing {TAG} tag points to {tag_commit}")
        release = api(f"{base}/releases", "--method", "POST", "-f", f"tag_name={TAG}",
                      "-f", f"name={TITLE}", "-f", f"body={NOTES}", "-F", "draft=true",
                      "-f", f"target_commitish={commit}")

    release_url = f"{base}/releases/{release['id']}"
    assets = {item["name"]: item for item in api(f"{release_url}/assets")}
    if release["draft"] and set(assets) - checksums.keys():
        raise ValueError("The existing draft contains additional assets")
    for name, expected in checksums.items():
        if name not in assets:
            if not release["draft"]:
                raise ValueError(f"The published release is missing {name}")
            gh("release", "upload", TAG, str(folder / name), "--repo", repo)
            assets = {item["name"]: item for item in api(f"{release_url}/assets")}
        item = assets[name]
        if item["state"] != "uploaded":
            raise ValueError(f"Incomplete release asset: {name}")
        digest = item.get("digest")
        if not digest:
            data = gh("api", f"{base}/releases/assets/{item['id']}",
                      "-H", "Accept: application/octet-stream")
            digest = "sha256:" + sha256(data).hexdigest()
        if digest != "sha256:" + expected:
            raise ValueError(f"The existing release asset differs: {name}")

    if release["draft"]:
        release = api(release_url, "--method", "PATCH", "-F", "draft=false")
    print(release["html_url"])


if __name__ == "__main__":
    publish()
