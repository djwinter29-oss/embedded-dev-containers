# embedded-dev-containers

Reusable Docker development environments for embedded systems. Each image has
its own Dockerfile and dependencies, with no shared base image. A repository
release gives all images the same version and source commit.

## Images

| Image | Purpose | Package | Guide |
| --- | --- | --- | --- |
| `ghcr.io/djwinter29-oss/zephyr-dev` | Zephyr builds, Ztest, FFF and Twister | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/zephyr-dev) | [Zephyr SDK and usage](images/zephyr-dev/README.md) |
| `ghcr.io/djwinter29-oss/pico-dev` | Raspberry Pi Pico SDK, Arm GNU, Rust, picotool, OpenOCD and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/pico-dev) | [Pico SDK, Rust and tools](images/pico-dev/README.md) |
| `ghcr.io/djwinter29-oss/stm32-dev` | STM32 Arm GNU, ST-LINK, OpenOCD, Rust and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/stm32-dev) | [Arm GNU, ST-LINK and Rust](images/stm32-dev/README.md) |
| `ghcr.io/djwinter29-oss/esp-idf-dev` | ESP32 ESP-IDF, Xtensa/RISC-V toolchains, Rust and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/esp-idf-dev) | [ESP-IDF and Rust](images/esp-idf-dev/README.md) |
| `ghcr.io/djwinter29-oss/embedded-c-dev` | Portable C/C++, Ceedling, Unity, CMock, GNU Arm tools and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/embedded-c-dev) | [C/C++ build and tests](images/embedded-c-dev/README.md) |
| `ghcr.io/djwinter29-oss/embedded-rust-dev` | Embedded Rust, native tests, Cortex-M/RISC-V cross-compilation and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/embedded-rust-dev) | [Rust host tests and targets](images/embedded-rust-dev/README.md) |

These images are implemented and independently buildable; stable publication
is repository-wide and maintainer-controlled. Toolchain pins live in each
image's Dockerfile and lock files, not in this guide. Package pages may show
development or legacy image-specific tags until a unified release is published.
Examples use this repository's published packages. Forks publish under their
own lowercase owner; replace `djwinter29-oss` in image references when using a
fork's packages.

All images include Python linting/type checking, test/coverage tools, serial/HID
libraries, HTTP/YAML helpers, packaging tools and headless Chromium testing.
C-capable images also include C/C++ formatting, static analysis and native
coverage tools. See each image's component table for details.

Package descriptions include a link to the corresponding image README. GHCR
does not support choosing a separate rendered package README within a monorepo;
see [per-image documentation metadata](docs/GITHUB-ACTIONS.md#per-image-documentation-in-ghcr).

Each image guide is the source of truth for its environment, build and run
examples, and image-specific validation. The images target `linux/amd64` and
`linux/arm64`; CI validates each on its native architecture. Linux Docker Engine,
Docker Desktop on macOS (including Apple Silicon), and Docker Desktop/WSL2 on
Windows can run the Linux images. Examples use a POSIX shell; on Windows, use
WSL2.

## Quick start

Choose an image above, then follow its guide for project mounts, run commands,
and any hardware setup. Check that image's GHCR page for available tags.

From your project directory, pull and start a published development image:

```sh
docker pull ghcr.io/djwinter29-oss/zephyr-dev:dev
docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  ghcr.io/djwinter29-oss/zephyr-dev:dev
```

Change the image name and tag to select another image and an available tag from its
package page. `dev` tracks unreleased builds and can move; use a full version
tag or digest in production. Image guides cover tool-specific commands,
hardware access, and host permission details.

## Versions and releases

Push a repository tag in `vMAJOR.MINOR.PATCH` format to release **all images
with the same version**, without the leading `v` in container tags.
The tag is the version source of truth; there are no per-image version files or
toolchain suffixes for new releases. Both architectures of every image are
built and validated, then one protected deployment approval publishes all
multi-platform tags and creates a GitHub Release with their digests.
Version tags are immutable. `latest` moves only by explicit maintainer action.

| Event | Result |
| --- | --- |
| Push `vMAJOR.MINOR.PATCH` | Builds and stages all images, then approval publishes the shared version and one GitHub Release |
| Push to `main` changing an image | Publishes `dev-<12-char-sha>` and the moving `dev` tag |
| Pull request matching validation paths | Runs lint for matching paths and validates affected images for build, test, or configuration changes. Root README-only changes do not trigger the workflow |
| Manual promotion | Moves `latest` to a validated release |

Unchanged images are rebuilt too. Platform images are pushed to run-specific
`candidate-*` staging tags before validation; these are not stable release references.
The shared version guarantees a common source commit, not byte-identical
rebuilds: OS packages can receive updates. Pin the recorded image digest when
you need the exact artifact. Existing image-scoped tags remain valid but no
longer trigger releases. For release steps, partial-publication recovery and
GHCR configuration, see
[Contributing: Releases](CONTRIBUTING.md#releases).

## Validation and maintenance

For dependency and version updates, refer to [CONTRIBUTING.md](CONTRIBUTING.md#dependency-updates)
for procedures to regenerate Python locks, checksums, and validate on both
architectures.

Run the image-specific validation command in its guide. CI runs validation on
both native architectures; a README example alone does not imply a remote CI
success.

Static checks (install [Hadolint](https://github.com/hadolint/hadolint/releases)
and [actionlint](https://github.com/rhysd/actionlint/releases), using the pins in
the [validation workflow](.github/workflows/validate.yml)):

```sh
hadolint images/*/Dockerfile
actionlint
for script in scripts/*.sh; do bash -n "$script"; done
python3 -m unittest discover -s tests -p test_ci_images.py -v
```

The build validates Dockerfile syntax; Hadolint adds Dockerfile best-practice
checks. Static checks alone do not prove an SDK works.

See [CONTRIBUTING.md](CONTRIBUTING.md) for adding images, dependency updates and
release preparation, and [SECURITY.md](SECURITY.md) for security reporting and
update expectations.

Repository-authored Dockerfiles, scripts and tests use the existing
[MIT licence](LICENSE). Containers also redistribute Linux distributions,
toolchains and dependencies under their respective licences; the OCI
`licenses=MIT` label describes repository-authored material, not every bundled
component. Retain upstream licence/copyright files, check redistribution
obligations when updating or adding tools, and provide corresponding source
where required. See [third-party notices](docs/THIRD-PARTY-NOTICES.md).

## Official references

Upstream links track current documentation. For a pinned image, select upstream
documentation matching the pins in that release's Dockerfile and lock files.

- [GitHub: publishing Docker images](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images)
- [GHCR authentication and visibility](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
