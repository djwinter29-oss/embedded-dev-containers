# Contributing

Keep images independently useful and buildable, with one repository-wide release
version. Discuss large toolchain additions before implementation. Do not add a
shared base merely to deduplicate a short package list.

## Repository map

- `images/<image>/` contains each image's Dockerfile, README and
  dependency locks or checksums.
- `scripts/` contains the CI image selector and validators for all images.
- `tests/` contains smoke fixtures for all images and the CI selector tests.
- `.github/` contains the shared build action, validation and publishing
  workflows, and Dependabot configuration.
- [`docs/GITHUB-ACTIONS.md`](docs/GITHUB-ACTIONS.md) describes the workflow
  triggers, shared build action, and image-selection behavior.
- `docs/` contains third-party notices.

The supported images are listed in the [README image table](README.md#images).
`esp-idf-dev` is the supported ESP-IDF image; there is no separate `esp-idf`
image. Keep images independent; do not add a shared base just to deduplicate a
short package list.

## Development

1. Make a focused change and update relevant usage/version documentation.
2. Run the README's static checks, local build and container validation.
3. If toolchain versions change, update the Dockerfile, applicable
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
6. Describe the change in the next repository-wide patch/minor/major release.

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

### Common development tools

All images keep independent `requirements.in` and `requirements.lock` files.
Use the pinned uv installation above to regenerate the standalone tool locks:

```sh
for image in pico-dev stm32-dev esp-idf-dev embedded-c-dev embedded-rust-dev; do
  /tmp/embedded-lock-tools/bin/uv --no-config pip compile \
    --index-url https://pypi.org/simple \
    --python-version 3.11 --universal --generate-hashes --no-emit-index-url \
    --output-file "images/$image/requirements.lock" \
    "images/$image/requirements.in"
done
```

The minimum Python target accounts for the Rust image's Debian base; universal
locks also support the Ubuntu images' newer Python. Keep direct tool pins
consistent unless an image has a documented compatibility requirement.
Update Zephyr's common pins too, using its separate recipe above so its pinned
upstream requirements remain included. Omit `--upgrade` when retaining existing
transitive pins is intended.
The images install into `/opt/venv` using `--require-hashes` and record
`/opt/python-packages.txt`. ESP-IDF's SDK-managed environment remains separate.

Pyright uses distribution-provided Node.js rather than downloading a runtime.
Playwright installs only Chromium's headless shell and its FFmpeg runtime into
`/opt/ms-playwright`, readable by the non-root user. Browser revisions come from
the hash-locked Playwright distribution, but browser archives are fetched by its
installer and do not have separate repository-maintained checksum locks.
LLVM analysis tools and Chromium increase image size; do not install additional
browser engines unless they are needed and validated.

All image validators run `scripts/validate-python.sh` against
`tests/python-smoke/`. This exercises Ruff lint/format checks, mypy, Pyright,
pytest/coverage, serial loopback, local HTTP/YAML, HID bindings, editable builds
and real headless Chromium rendering. HID enumeration is not physical-device
access validation. Changes to the helper or fixtures select all images for
native AMD64 and ARM64 CI validation.

C-capable images also run `scripts/validate-c-tools.sh` against
`tests/c-tools-smoke/`. It checks clang-format, clang-tidy and cppcheck, then
compiles and runs a host GCC coverage fixture through gcov, LCOV/genhtml and
gcovr, requiring full line coverage. Changes select only C-capable images.
Use each cross-compiler's matching gcov for its output; native smoke coverage
does not validate firmware instrumentation, target data extraction or Twister
coverage collection. Keep these shared inputs registered in the image selector.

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

Keep the lock's Linux platforms and include the update in the next repository
release. Unity and CMock come from that Ceedling distribution; do not install
unrelated copies.

### Rust toolchain

Update the official base tag **and** digest, `RUST_VERSION` and
documentation together. Run the host tests and every installed bare-metal
target build. The smoke crate has a committed Cargo lock and no external crates;
adding dependencies requires reviewing and updating that lock.

## Releases

All images share the version in a repository tag: `v1.2.3` publishes every
image as `ghcr.io/OWNER/<image>:1.2.3` from the same commit, even if only one
image changed. The tag is the only release-version input; no version files need
updating. Toolchain versions remain pinned in Dockerfiles and locks.
Major versions indicate breaking changes to any image or workflow; minor
versions add compatible capabilities; patch versions fix or refresh an
environment, including security rebuilds. Never move a release tag or overwrite
a published image with different artifacts.

1. Merge the reviewed changes to the default branch. Confirm relevant
   **Validate images** checks passed; the release workflow always rebuilds and
   validates all images on both architectures.
2. Configure the `ghcr-release` protected environment and GHCR write access as
   described in [Workflow and GHCR configuration](#workflow-and-ghcr-configuration).
3. Create and push an annotated repository tag on the reviewed default-branch
   commit. Choose an unused version across **all packages**, including
   existing legacy SemVer aliases:

   ```sh
   git fetch origin main
   VERSION=1.2.3  # Example: select the next unused repository release version.
   git tag -a "v$VERSION" origin/main -m "Release $VERSION"
   git push origin "v$VERSION"
   ```

4. The tag push starts **Publish images** automatically. Do not dispatch the
   same tag separately. Each native platform
   build is pushed to a run-specific GHCR staging tag, then pulled and validated
   by digest.
5. Once all platform builds pass, open the workflow's **Review deployments**,
   select `ghcr-release`, and approve. There is one final publishing job, not
   separate approval gates for each image or architecture.
6. The job checks every image's version tag for conflicts, publishes the
   multi-platform manifests from the recorded staging digests, verifies their
   platforms, and creates a single GitHub Release. Its notes and attached
   `release-manifest.json` record the common source commit and image digests.
   An existing published release keeps its title and notes; generated notes
   are attached as `release-notes.md` when they differ.
7. Check GHCR visibility and add relevant dependency/security changes to the
   generated release notes. The workflow leaves `latest` unchanged by default.

### Workflow and GHCR configuration

- Only stable `vMAJOR.MINOR.PATCH` tags are accepted, without leading zeroes,
  prerelease suffixes or build metadata. The tagged commit must be on the
  default branch. Publishing a GitHub Release is now an output, not a trigger.
- Releases are serialized repository-wide. Wait for one release to finish
  before pushing the next tag; GitHub replaces an older pending run when a
  third run enters the same concurrency group.
- Staging uses `candidate-<run-id>-<attempt>-<arch>` tags and package-write
  permission **before approval**. Only the final `publish-release` job uses
  the protected `ghcr-release` environment and can create GitHub Releases.
  Staged images may be unvalidated and are not stable consumer references.
- All platform builds must succeed before any stable version tag is published.
  GHCR cannot atomically publish all packages: a registry or GitHub API failure
  can leave a partial release. Re-run **failed jobs only** to reuse validated
  digest records (retained for 30 days). Existing version tags are accepted
  only if they reference those exact platform digests; different artifacts are
  never overwritten. A full rebuild can change OS packages, so choose a new
  repository version if candidate digests differ.
- If all images published but GitHub Release creation failed, download the run's
  `release-summary` artifact and complete the GitHub Release manually; do not
  rebuild or move tags to repair release notes/assets. An old run uses the
  workflow from its tagged commit, so rerunning it cannot apply a later fix.
- Manual **Publish images** dispatch on `main` accepts an existing root release
  tag and rebuilds all images. Use it only to recover a missing run or make an
  intentional new attempt, not alongside the automatic tag-push run.
  `promote_latest` optionally moves `latest` for all images after every
  versioned manifest passes verification. To promote an already published
  release without rebuilding, run this once per image:
  `docker buildx imagetools create --tag ghcr.io/OWNER/IMAGE:latest ghcr.io/OWNER/IMAGE:VERSION`
  with a token that has `write:packages`.
- Keep successful staging package versions: release indexes reference their
  platform digests. Delete only failed or abandoned candidates that no
  published manifest references. Removing a backing platform version can
  break a released multi-platform image.
- Pushes to `main` publish `dev` and `dev-<sha>` tags for changed images; they
  never move `latest`. Dev builds also push `candidate-dev-*` tags before
  validation. Clean up only unreferenced candidate and old dev package versions;
  published indexes depend on their platform digests.
- The weekly clean validation rebuild detects upstream/package breakage; it
  does not publish or automatically release security updates.
- Publishing uses `GITHUB_TOKEN` with package-write permission only on publish
  jobs. Actions are commit-pinned, checkout credentials are not persisted, and
  no `pull_request_target` workflow executes untrusted code.

Before the first publish, configure the GitHub environments and package:

- **ghcr-dev**: restrict deployments to the default branch; reviewers are not
  required.
- **ghcr-release**: require reviewers and allow root release tags (`v*`) plus
  `main` for manual dispatch. Protect the default branch and `v*` tags as well;
  environment approvals are enforced only when configured in repository
  settings.
- Ensure Actions can write packages. After each package's first push, set its
  visibility to public if anonymous pulls are desired; a public repository
  does not make newly created packages public automatically.

### Migration from image-scoped releases

- Merge the unified workflow before creating the first root release tag.
- Replace image-scoped deployment/tag protection patterns with `v*`, retaining
  default-branch protection and manual-dispatch access.
- Existing `<image>/v<VERSION>` tags, package tags and digests remain unchanged.
  They no longer trigger the new publisher. Per-image `version` files have
  been removed; shared versions have no toolchain suffix or extra SemVer alias.
- Finish or cancel any old per-image publishing runs before starting the first
  unified release. Do not reuse legacy SemVer aliases already present in any
  package.
## Adding an image

- Add `images/<name>/Dockerfile`, a README and any image-specific lock files.
- Add a small runtime validation script and representative tests.
- Add its files to `.dockerignore`.
- Register its name in `IMAGES` in `scripts/ci-images.py`. It will join every
  repository release. Keep documentation count-neutral as the image registry grows.
  Name its fixtures
  `tests/<image-without-dev>-smoke` and validator
  `scripts/validate-<image-without-dev>.sh`; the shared action resolves these names.
- Extend the path-selection tests if new shared inputs are added. Reuse
  `build-image` for Buildx/cache and runtime checks rather than copying workflows.
- Use `ghcr.io/${repository_owner_lowercase}/<name>:MAJOR.MINOR.PATCH` for
  repository-wide releases; do not add image-scoped version files or tags.
- Add appropriate dependency update configuration and document supported hosts,
  exact significant versions, usage, test coverage and redistribution terms.
- Include the image-specific README URL in its OCI description and documentation
  labels, with `DOCUMENTATION_REF` defaulting to `main`. CI pins it to the source
  commit and publishes the same metadata on multi-platform indexes; see
  [GHCR documentation metadata](docs/GITHUB-ACTIONS.md#per-image-documentation-in-ghcr).
- Mark the image implemented in the README only after end-to-end validation.

Do not install Ceedling in `zephyr-dev`. The `embedded-c-dev` image owns
Ceedling, Unity and CMock; Zephyr testing uses its own Ztest/FFF/Twister stack.
