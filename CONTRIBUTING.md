# Contributing

Keep images independently useful and independently releasable. Discuss large
toolchain additions before implementation. Do not add a shared base merely to
deduplicate a short package list.

## Layout

```text
images/
  zephyr-dev/
    Dockerfile
    version
    requirements.in
    requirements.lock
    sdk-sha256.sum
scripts/
  validate-zephyr.sh
tests/
  zephyr-smoke/
.github/
  actions/build-zephyr/
  workflows/validate.yml
  workflows/publish.yml
  dependabot.yml
```

`embedded-c`, `rust-embedded` and `esp-idf` are roadmap entries, not placeholder
images. `embedded-base` is an optional roadmap entry, not a required parent
image. Create their directories only when there is a useful implementation;
introduce a shared base only when actual image overlap justifies its maintenance
and release coupling.

## Development

1. Make a focused change and update relevant usage/version documentation.
2. Run the README's static checks, local build and container validation.
3. If toolchain versions change, update the Dockerfile, version suffix, SDK
   checksums, Python lock input, version assertions and documentation together.
4. Open a pull request. CI validates AMD64 and ARM64 independently.
5. Never include credentials, private package indexes or proprietary SDKs.

The Docker build context is the repository root. The root `.dockerignore` is an
allowlist; add a new image's files to it when introducing that image.
Only image inputs, test inputs, shared scripts and workflow changes trigger
expensive PR builds. Documentation-only changes do not.
Keep volatile OCI revision/timestamp arguments and labels after installation
layers so each release's metadata does not invalidate toolchain caches.

## Dependency updates

Dependabot proposes weekly GitHub Actions commit and Ubuntu base digest updates.
Review Ubuntu upgrades rather than automatically changing the OS series.
Zephyr, SDK, Python dependencies and standalone lint tool pins require a reviewed
maintainer update. Check upstream security advisories at least monthly and before
releasing; the scheduled clean build is a compatibility check, not a CVE scanner.

For Python updates, install [uv](https://docs.astral.sh/uv/) **0.13.15** in a
temporary virtual environment. The compiler targets Python 3.12 and emits
cross-platform markers and hashes for both Linux architectures:

```sh
python3 -m venv /tmp/embedded-lock-tools
/tmp/embedded-lock-tools/bin/pip install --index-url https://pypi.org/simple uv==0.13.15
/tmp/embedded-lock-tools/bin/uv --no-config pip compile \
  --index-url https://pypi.org/simple \
  --python-version 3.12 --universal --generate-hashes --no-emit-index-url \
  --upgrade \
  --output-file images/zephyr-dev/requirements.lock \
  images/zephyr-dev/requirements.in
```

Use a clean public-index configuration; do not emit local authenticated index
URLs into the lock file. Without `--upgrade`, uv prefers existing locked
versions. Inputs reference the exact Zephyr commit; update them when Zephyr moves.
Do not edit the generated hashes manually.

The SDK uses upstream minimal and individual GNU toolchain archives, verified
against committed SHA-256 values before extraction. It installs host tools at
their final path using the upstream hosttools installer (the host-tool step of
SDK setup), avoiding interactive setup and additional unchecked downloads.
Verify new checksums against the official release through a trusted channel.
Retain SDK/compiler licence files. Prefer selectively adding toolchains over
shipping every SDK architecture by default.

For an update:

1. Verify the supported Zephyr/SDK pairing against version-specific official docs.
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

## Releases

1. Merge the reviewed change and version bump to the default branch. Confirm
   **Validate images** passed on both architectures.
2. Configure the `ghcr-release` protected environment and GHCR write access as
   described in the README.
3. Create and push a matching image-scoped tag:

   ```sh
   VERSION=$(cat images/zephyr-dev/version)
   git tag -a "zephyr-dev/v$VERSION" -m "Release zephyr-dev $VERSION"
   git push origin "zephyr-dev/v$VERSION"
   ```

4. Either publish a stable GitHub Release for that tag (versioned image only),
   **or** dispatch **Publish zephyr-dev** for that tag. Select `promote_latest`
   only when this is the intended default environment. Avoid launching both
   paths for the same version.
5. Approve the environment deployments. The workflow freshly builds and
   validates each native architecture, pushes the exact tested images, and
   assembles the multi-platform tag only after both pass.
6. Check the GHCR visibility, image metadata and platform manifest. Record the
   resulting digest and relevant dependency/security changes in release notes.

Do not move release tags. Failed partial publications may leave architecture
tags; they do not represent a complete release. Prefer a new patch version after
a dependency or security refresh. `latest` is intentionally opt-in and should
never be used to recover reproducibility.

## Adding an image

- Add `images/<name>/Dockerfile`, a version file and any image-specific lock files.
- Add a small runtime validation script and representative tests.
- Add its files to `.dockerignore`.
- Add a path-filtered validation job/workflow and image-specific release trigger.
  Reuse established Buildx/cache, least-privilege and tested-artifact publishing
  patterns, not Zephyr-specific dependencies.
- Add a small composite action only if build/validation genuinely need reuse.
- Use `ghcr.io/${repository_owner_lowercase}/<name>` and `<name>/v<VERSION>`
  release tags. Only matching releases may publish that image.
- Add appropriate dependency update configuration and document supported hosts,
  exact significant versions, usage, test coverage and redistribution terms.
- Mark the image implemented in the README only after end-to-end validation.

Do not install Ceedling in `zephyr-dev`. The planned `embedded-c` image owns
Ceedling, Unity and CMock; Zephyr testing uses its own Ztest/FFF/Twister stack.
