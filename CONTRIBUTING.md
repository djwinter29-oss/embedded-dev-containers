# Contributing

Keep images independently useful and independently releasable. Discuss large
toolchain additions before implementation. Do not add a shared base merely to
deduplicate a short package list.

## Repository map

- `images/<image>/` contains each image's Dockerfile, version, README and
  dependency locks or checksums.
- `scripts/` contains the CI image selector and validators for all six images.
- `tests/` contains smoke fixtures for all six images and the CI selector tests.
- `.github/` contains the shared build action, validation and publishing
  workflows, and Dependabot configuration.
- [`docs/GITHUB-ACTIONS.md`](docs/GITHUB-ACTIONS.md) describes the workflow
  triggers, shared build action, and image-selection behavior.
- `docs/` contains third-party notices.

The six supported images are listed in the [README image table](README.md#images).
`esp-idf-dev` is the supported ESP-IDF image; there is no separate `esp-idf`
image. Keep images independent; do not add a shared base just to deduplicate a
short package list.

## Development

1. Make a focused change and update relevant usage/version documentation.
2. Run the README's static checks, local build and container validation.
3. If toolchain versions change, update the Dockerfile, version suffix, applicable
   dependency locks/checksums, version assertions and documentation together.
4. Open a pull request. CI validates AMD64 and ARM64 independently.
5. Never include credentials, private package indexes or proprietary SDKs.

The Docker build context is the repository root. The root `.dockerignore` is an
allowlist; add a new image's files to it when introducing that image.
Only image inputs, test inputs, shared scripts and workflow changes trigger
expensive PR builds. Documentation-only changes do not.
Keep volatile OCI revision/timestamp arguments and labels after installation
layers so each release's metadata does not invalidate toolchain caches.

## Dependency updates

Dependabot proposes weekly updates for GitHub Actions, Docker bases and Ruby
dependencies. Review OS and Rust version changes rather than automatically
changing release series. Zephyr, SDK, Python dependencies and standalone lint
tool pins need a maintainer review. Check upstream security advisories at least
monthly and before releases; scheduled clean builds check compatibility, not
vulnerabilities.

### Cross-image update checklist

For changes to an image's tools or dependencies:

1. Verify supported compiler/framework pairings against version-specific official
   docs, including Zephyr/SDK compatibility for that image.
2. Pin the source commit, release archives/checksums and significant Python tools.
3. Regenerate and review the lock, including licences and new transitive packages.
4. Build with `--no-cache --pull`, then run all validation on both architectures.
5. Scan the candidate, for example `trivy image zephyr-dev:local` using a current
   Trivy vulnerability database. Triage findings; document accepted exceptions
   with an owner and expiry. Scanning is a maintainer step, not currently CI-gated.
6. Increment the environment patch/minor/major version as appropriate.

No floating Python install or SDK `latest` download belongs in a Dockerfile.
OS packages are intentionally not frozen to obsolete security patches. Published
image digests, package inventories and the manifest commit identify each actual
environment.

### Zephyr Python dependencies

To update Zephyr's Python lock, install [uv](https://docs.astral.sh/uv/)
**0.13.15** in a temporary virtual environment. This recipe targets Python 3.12
and generates hashes for both Linux architectures:

```sh
python3 -m venv /tmp/embedded-lock-tools
/tmp/embedded-lock-tools/bin/pip install \
  --index-url https://pypi.org/simple uv==0.13.15
/tmp/embedded-lock-tools/bin/uv --no-config pip compile \
  --index-url https://pypi.org/simple \
  --python-version 3.12 --universal --generate-hashes --no-emit-index-url \
  --upgrade \
  --output-file images/zephyr-dev/requirements.lock \
  images/zephyr-dev/requirements.in
```

This command updates only Zephyr's lock. Update other images' Python locks
separately, using their own inputs and target versions. Use a clean public-index
configuration; do not write authenticated index URLs into lock files. Without
`--upgrade`, uv prefers existing locked versions. Zephyr's inputs reference an
exact source commit; update them when Zephyr moves. Do not edit generated hashes.

### Zephyr SDK

The SDK uses upstream minimal and individual GNU toolchain archives, verified
against committed SHA-256 values before extraction. It installs host tools at
their final path using the upstream hosttools installer (the host-tool step of
SDK setup), avoiding interactive setup and additional unchecked downloads.
Verify new checksums against the official release through a trusted channel.
Retain SDK/compiler licence files. Prefer selectively adding toolchains over
shipping every SDK architecture by default.

### C/C++ dependencies

Update the exact Ceedling version in `Gemfile` and the Dockerfile together.
Then run this with a compatible Ruby installation:

```sh
bundle _2.6.9_ lock \
  --gemfile images/embedded-c-dev/Gemfile \
  --update --add-checksums
```

Keep the lock's Linux platforms and increment the image version. Unity and
CMock come from that Ceedling distribution; do not install unrelated copies.

### Rust toolchain

Update the official base tag **and** digest, `RUST_VERSION`, version suffix and
documentation together. Run the host tests and every installed bare-metal
target build. The smoke crate has a committed Cargo lock and no external crates;
adding dependencies requires reviewing and updating that lock.

## Releases

Each image is independently versioned in `images/<image>/version`. Increment
the environment version for every published change, including security rebuilds.
Major versions indicate breaking environment/workflow changes; minor versions
add compatible capabilities; patch versions fix or refresh an existing
environment. Update the descriptive suffix when a significant toolchain version
changes. Never reuse a published version or move a release tag.

1. Merge the reviewed change and version bump to the default branch. Confirm
   **Validate images** passed on both architectures.
2. Configure the `ghcr-release` protected environment and GHCR write access as
   described in [Workflow and GHCR configuration](#workflow-and-ghcr-configuration).
3. Create and push a matching image-scoped tag:

   ```sh
   # Choose an image name from the README image table.
   IMAGE=zephyr-dev
   VERSION=$(cat "images/$IMAGE/version")
   git tag -a "$IMAGE/v$VERSION" -m "Release $IMAGE $VERSION"
   git push origin "$IMAGE/v$VERSION"
   ```

4. Either publish a stable GitHub Release for that tag (versioned image only),
   **or** dispatch **Publish images** for that tag. Select `promote_latest`
   only when this is the intended default environment. Avoid launching both
   paths for the same version.
5. Approve the environment deployments. The workflow freshly builds and
   validates each native architecture, pushes the exact tested images, and
   assembles the multi-platform tag only after both pass.
6. Check the GHCR visibility, image metadata and platform manifest. Record the
   resulting digest and relevant dependency/security changes in release notes.

### Workflow and GHCR configuration

- Stable GitHub Releases publish only registered image-scoped tags that match
  the image's version file and point to a commit on the default branch. Drafts,
  prereleases and releases for unregistered image names do not publish.
- Release publishing adds the immutable SemVer alias (for example `1.0.0`) and
  refuses to overwrite an existing version tag.
- The release-event workflow skips publishing if no image inputs changed since
  the previous tag. A manual **Publish images** dispatch validates the tag and
  bypasses that no-change check.
- Both native architectures must pass validation before the versioned
  multi-platform image and SemVer alias are published. A failed partial
  publication can leave architecture-specific tags; these are not consumer
  release references.
- Only a manual **Publish images** dispatch with `promote_latest` enabled moves
  `latest` through the workflow. To manually point it at an existing validated
  release instead, run
  `docker buildx imagetools create --tag ghcr.io/OWNER/IMAGE:latest ghcr.io/OWNER/IMAGE:VERSION`
  with a token that has `write:packages`.
- Pushes to `main` publish `dev` and `dev-<sha>` tags for changed images; they
  never move `latest`. Periodically clean up old `dev-<sha>-<arch>` package
  versions (for example, retain about the last 10).
- The weekly clean validation rebuild detects upstream/package breakage; it
  does not publish or automatically release security updates.
- Publishing uses `GITHUB_TOKEN` with package-write permission only on publish
  jobs. Actions are commit-pinned, checkout credentials are not persisted, and
  no `pull_request_target` workflow executes untrusted code.

Before the first publish, configure the GitHub environments and package:

- **ghcr-dev**: restrict deployments to the default branch; reviewers are not
  required.
- **ghcr-release**: require reviewers and restrict deployments to image-scoped
  release tags. Protect the default branch and release tag patterns as well;
  environment approvals are enforced only when configured in repository
  settings.
- Ensure Actions can write packages. After each package's first push, set its
  visibility to public if anonymous pulls are desired; a public repository
  does not make newly created packages public automatically.

## Adding an image

- Add `images/<name>/Dockerfile`, a version file and any image-specific lock files.
- Add a small runtime validation script and representative tests.
- Add its files to `.dockerignore`.
- Register its version suffix in `scripts/ci-images.py` and its name in the
  publish workflow's pre-checkout release allowlist. Name its fixtures
  `tests/<image-without-dev>-smoke` and validator
  `scripts/validate-<image-without-dev>.sh`; the shared action resolves these names.
- Extend the path-selection tests if new shared inputs are added. Reuse
  `build-image` for Buildx/cache and runtime checks rather than copying workflows.
- Use `ghcr.io/${repository_owner_lowercase}/<name>` and `<name>/v<VERSION>`
  release tags. Only matching releases may publish that image.
- Add appropriate dependency update configuration and document supported hosts,
  exact significant versions, usage, test coverage and redistribution terms.
- Mark the image implemented in the README only after end-to-end validation.

Do not install Ceedling in `zephyr-dev`. The `embedded-c-dev` image owns
Ceedling, Unity and CMock; Zephyr testing uses its own Ztest/FFF/Twister stack.
