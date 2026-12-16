#!/usr/bin/env python3
"""Image metadata and path selection shared by validation and release workflows."""

import argparse
import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
IMAGES = (
    "zephyr-dev",
    "pico-dev",
    "stm32-dev",
    "esp-idf-dev",
    "embedded-c-dev",
    "embedded-rust-dev",
)
SHARED_PATHS = (
    ".dockerignore",
    ".github/actions/build-image/",
    ".github/workflows/validate.yml",
    ".github/workflows/publish.yml",
    ".github/workflows/publish-dev.yml",
    "scripts/ci-images.py",
    "scripts/validate-python.sh",
    "tests/python-smoke/",
)


def release_version(tag):
    if not re.fullmatch(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", tag):
        raise ValueError("Expected a stable repository release tag: vMAJOR.MINOR.PATCH")
    return tag[1:]


def image_metadata(name, revision, owner, release_tag=""):
    dev_tag = f"dev-{revision[:12]}"
    return {
        "version": release_version(release_tag) if release_tag else dev_tag,
        "dev_tag": dev_tag,
        "image": f"ghcr.io/{owner.lower()}/{name}",
        "revision": revision,
        "created": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "script": f"validate-{name.removesuffix('-dev')}.sh",
    }


def affected_images(paths):
    paths = [path for path in paths if not path.endswith(".md")]
    if any(
        path == shared or (shared.endswith("/") and path.startswith(shared))
        for path in paths
        for shared in SHARED_PATHS
    ):
        return list(IMAGES)
    return [
        name
        for name in IMAGES
        if any(
            path.startswith((f"images/{name}/", f"tests/{name.removesuffix('-dev')}-smoke/"))
            or path == f"scripts/validate-{name.removesuffix('-dev')}.sh"
            or (name != "embedded-rust-dev"
                and (path == "scripts/validate-c-tools.sh"
                     or path.startswith("tests/c-tools-smoke/")))
            for path in paths
        )
    ]


def matrix_for(names):
    return {
        "include": [
            {"image": name, "architecture": arch, "runner": runner}
            for name in names
            for arch, runner in (("amd64", "ubuntu-24.04"), ("arm64", "ubuntu-24.04-arm"))
        ]
    }


def image_annotations(name, revision, labels):
    documentation = (
        f"https://github.com/{os.environ['GITHUB_REPOSITORY']}"
        f"/blob/{revision}/images/{name}/README.md"
    )
    if labels.get("org.opencontainers.image.documentation") != documentation:
        raise ValueError(f"{name}: documentation must reference this image's README at {revision}")
    description = labels.get("org.opencontainers.image.description")
    if (not isinstance(description, str) or not 1 <= len(description) <= 512
            or documentation not in description or "\n" in description or "\r" in description):
        raise ValueError(f"{name}: description must include the README URL and fit GHCR's 512-character limit")
    return {
        "org.opencontainers.image.description": description,
        "org.opencontainers.image.documentation": documentation,
    }


def registry_manifest(image, reference):
    repository = image.removeprefix("ghcr.io/")
    credentials = f"{os.environ['GITHUB_ACTOR']}:{os.environ['GH_TOKEN']}"
    authorization = base64.b64encode(credentials.encode()).decode()
    query = urlencode({"service": "ghcr.io", "scope": f"repository:{repository}:pull"})
    token_request = Request(
        f"https://ghcr.io/token?{query}",
        headers={"Authorization": f"Basic {authorization}"},
    )
    with urlopen(token_request, timeout=60) as response:
        token = json.load(response)["token"]
    request = Request(
        f"https://ghcr.io/v2/{repository}/manifests/{reference}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": ", ".join((
                "application/vnd.oci.image.index.v1+json",
                "application/vnd.docker.distribution.manifest.list.v2+json",
            )),
        },
    )
    try:
        with urlopen(request, timeout=60) as response:
            digest = response.headers["Docker-Content-Digest"]
            if not digest or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
                raise ValueError(f"{image}:{reference}: registry returned an invalid digest")
            return digest, json.load(response)
    except HTTPError as error:
        if error.code == 404:
            return None
        raise


def release_candidates(directory, version, revision, names=IMAGES):
    candidates = {}
    for name in names:
        image = f"ghcr.io/{os.environ['GITHUB_REPOSITORY_OWNER'].lower()}/{name}"
        platforms = {}
        annotations = None
        for architecture in ("amd64", "arm64"):
            record = json.loads((directory / f"{name}-{architecture}.json").read_text())
            expected = {
                "image": image, "architecture": architecture,
                "version": version, "revision": revision,
            }
            if any(record.get(key) != value for key, value in expected.items()):
                raise ValueError(f"{name}/{architecture}: staging metadata does not match publication")
            digest = record.get("digest", "")
            if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
                raise ValueError(f"{name}/{architecture}: invalid staging digest")
            platforms[f"linux/{architecture}"] = digest
            current_annotations = image_annotations(name, revision, record["annotations"])
            if annotations is not None and current_annotations != annotations:
                raise ValueError(f"{name}: platform documentation annotations disagree")
            annotations = current_annotations
        candidates[name] = {"image": image, "platforms": platforms, "annotations": annotations}
    return candidates


def matching_manifest(manifest, candidate):
    entries = manifest.get("manifests", [])
    actual = {
        f"{entry['platform']['os']}/{entry['platform']['architecture']}": entry["digest"]
        for entry in entries
    }
    return (
        len(entries) == len(candidate["platforms"]) and actual == candidate["platforms"]
        and all(
            manifest.get("annotations", {}).get(key) == value
            for key, value in candidate["annotations"].items()
        )
    )


def manifest_command(candidate, tags):
    image = candidate["image"]
    command = ["docker", "buildx", "imagetools", "create"]
    for tag in tags:
        command.extend(["--tag", f"{image}:{tag}"])
    for key, value in candidate["annotations"].items():
        command.extend(["--annotation", f"index:{key}={value}"])
    command.extend(f"{image}@{digest}" for digest in candidate["platforms"].values())
    return command


def publish_dev(name, revision, directory):
    version = f"dev-{revision[:12]}"
    candidate = release_candidates(directory, version, revision, (name,))[name]
    image = candidate["image"]
    for platform, digest in candidate["platforms"].items():
        architecture = platform.split("/")[1]
        subprocess.run([
            "docker", "buildx", "imagetools", "create", "--prefer-index=false",
            "--tag", f"{image}:{version}-{architecture}", f"{image}@{digest}",
        ], check=True)
    subprocess.run(manifest_command(candidate, (version, "dev")), check=True)
    for tag in (version, "dev"):
        result = registry_manifest(image, tag)
        if result is None or not matching_manifest(result[1], candidate):
            raise RuntimeError(f"{image}:{tag}: published manifest does not match validated platforms or documentation")
        print(f"Verified {image}:{tag}@{result[0]}", flush=True)


def publish_release(tag, revision, directory, promote_latest=False):
    version = release_version(tag)
    candidates = release_candidates(directory, version, revision)
    existing = {}
    # Check every image before changing any stable tag; retry only identical candidates.
    for name, candidate in candidates.items():
        existing[name] = registry_manifest(candidate["image"], version)
        if existing[name] and not matching_manifest(existing[name][1], candidate):
            raise ValueError(
                f"{candidate['image']}:{version} already exists with different images or documentation"
            )

    manifest = {"version": version, "revision": revision, "images": {}}
    for name, candidate in candidates.items():
        image = candidate["image"]
        reference = f"{image}:{version}"
        result = existing[name]
        if result is None:
            subprocess.run(manifest_command(candidate, (version,)), check=True)
            result = registry_manifest(image, version)
        if result is None or not matching_manifest(result[1], candidate):
            raise RuntimeError(
                f"{reference}: published manifest does not match validated platforms or documentation"
            )
        manifest["images"][name] = {
            "reference": reference, "digest": result[0], "platforms": candidate["platforms"],
        }
        print(f"Verified {reference}@{result[0]}", flush=True)

    Path("release-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    if promote_latest:
        for candidate in manifest["images"].values():
            image = candidate["reference"].rsplit(":", 1)[0]
            subprocess.run([
                "docker", "buildx", "imagetools", "create", "--tag", f"{image}:latest",
                f"{image}@{candidate['digest']}",
            ], check=True)
    notes = [
        f"All six images use version `{version}` and source commit `{revision}`.",
        "Each image passed validation on native linux/amd64 and linux/arm64 runners.",
        "Validation does not test physical hardware or flashing.",
        "",
        "| Image | Multi-platform digest |",
        "| --- | --- |",
    ]
    notes.extend(
        f"| `{candidate['reference']}` | `{candidate['digest']}` |"
        for candidate in manifest["images"].values()
    )
    notes.extend(("", "See `release-manifest.json` for platform digests.",
                  "Pinned dependencies improve repeatability; image digests identify exact artifacts."))
    Path("release-notes.md").write_text("\n".join(notes) + "\n")


def publish_github_release(tag):
    release_version(tag)
    request = Request(
        f"{os.environ['GITHUB_API_URL']}/repos/{os.environ['GITHUB_REPOSITORY']}/releases/tags/{tag}",
        headers={
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "Accept": "application/vnd.github+json",
        },
    )
    try:
        with urlopen(request, timeout=60) as response:
            release = json.load(response)
    except HTTPError as error:
        if error.code != 404:
            raise
        subprocess.run([
            "gh", "release", "create", tag, "--verify-tag", "--title", tag,
            "--notes-file", "release-notes.md", "release-manifest.json",
        ], check=True)
        return

    if release["draft"] or release["prerelease"]:
        raise ValueError(f"{tag}: existing release must be published and not a prerelease")

    assets = {asset["name"] for asset in release["assets"]}
    required = ["release-manifest.json"]
    if release["body"] != Path("release-notes.md").read_text():
        required.append("release-notes.md")
    missing = []
    with tempfile.TemporaryDirectory() as directory:
        for name in required:
            if name not in assets:
                missing.append(name)
                continue
            subprocess.run([
                "gh", "release", "download", tag, "--pattern", name, "--dir", directory,
            ], check=True)
            existing = (Path(directory) / name).read_bytes()
            if name == "release-manifest.json":
                matches = json.loads(existing) == json.loads(Path(name).read_bytes())
            else:
                matches = existing == Path(name).read_bytes()
            if not matches:
                raise ValueError(f"{tag}: existing {name} differs from generated metadata")
    if missing:
        subprocess.run(["gh", "release", "upload", tag, *missing], check=True)
    print(f"Verified GitHub Release {tag}; existing title and notes preserved", flush=True)


def write_outputs(values):
    text = "".join(f"{key}={value}\n" for key, value in values.items())
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write(text)
    else:
        print(text, end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    metadata = commands.add_parser("metadata")
    metadata.add_argument("image", choices=IMAGES)
    metadata.add_argument("--release-tag", default="")
    annotations = commands.add_parser("annotations")
    annotations.add_argument("image", choices=IMAGES)
    annotations.add_argument("revision")
    release = commands.add_parser("release")
    release.add_argument("tag")
    publish = commands.add_parser("publish-release")
    publish.add_argument("tag")
    publish.add_argument("revision")
    publish.add_argument("directory", type=Path)
    publish.add_argument("--promote-latest", action="store_true")
    github_release = commands.add_parser("publish-github-release")
    github_release.add_argument("tag")
    dev = commands.add_parser("publish-dev")
    dev.add_argument("image", choices=IMAGES)
    dev.add_argument("revision")
    dev.add_argument("directory", type=Path)
    commands.add_parser("matrix")
    args = parser.parse_args()
    if args.command == "annotations":
        print(json.dumps(image_annotations(args.image, args.revision, json.load(sys.stdin))))
        return
    if args.command == "metadata":
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        write_outputs(image_metadata(
            args.image, revision, os.environ["GITHUB_REPOSITORY_OWNER"], args.release_tag
        ))
        return

    if args.command == "release":
        write_outputs({
            "version": release_version(args.tag),
            "matrix": json.dumps(matrix_for(IMAGES), separators=(",", ":")),
            "images": json.dumps(IMAGES),
        })
        return

    if args.command == "publish-release":
        publish_release(args.tag, args.revision, args.directory, args.promote_latest)
        return
    if args.command == "publish-github-release":
        publish_github_release(args.tag)
        return
    if args.command == "publish-dev":
        publish_dev(args.image, args.revision, args.directory)
        return

    event_name = os.environ["GITHUB_EVENT_NAME"]
    if event_name in ("workflow_dispatch", "schedule"):
        names = list(IMAGES)
    else:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
        if event_name == "pull_request":
            before, after = event["pull_request"]["base"]["sha"], event["pull_request"]["head"]["sha"]
        elif event_name == "push":
            before, after = event["before"], event["after"]
        else:
            raise ValueError(f"Unsupported event: {event_name}")
        if before == "0" * 40:
            names = list(IMAGES)
        else:
            changed = subprocess.check_output(
                ["git", "diff", "--name-only", "-z", before, after], cwd=ROOT, text=True
            )
            names = affected_images([path for path in changed.split("\0") if path])
    write_outputs({
        "matrix": json.dumps(matrix_for(names), separators=(",", ":")),
        "images": json.dumps(names),
        "has_changes": str(bool(names)).lower(),
    })


if __name__ == "__main__":
    main()
