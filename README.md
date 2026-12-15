# embedded-dev-containers

Reusable Docker development environments for embedded systems. Each image has
its own Dockerfile and dependencies, with no shared base image. A repository
release gives all six images the same version and source commit.

## Images

| Image | Toolchain highlights | Purpose | Package | Guide |
| --- | --- | --- | --- | --- |
| `ghcr.io/OWNER/zephyr-dev` | Zephyr 4.5.0, SDK 1.0.1 | Zephyr builds, Ztest, FFF and Twister | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/zephyr-dev) | [Zephyr SDK and usage](images/zephyr-dev/README.md) |
| `ghcr.io/OWNER/pico-dev` | Pico SDK 2.3.0, Arm GNU 13.3.rel1 | Raspberry Pi Pico SDK, Arm GNU, Rust, picotool, OpenOCD and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/pico-dev) | [Pico SDK, Rust and tools](images/pico-dev/README.md) |
| `ghcr.io/OWNER/stm32-dev` | Arm GNU 13.3.rel1, Rust 1.100.1 | STM32 Arm GNU, ST-LINK, OpenOCD, Rust and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/stm32-dev) | [Arm GNU, ST-LINK and Rust](images/stm32-dev/README.md) |
| `ghcr.io/OWNER/esp-idf-dev` | ESP-IDF 5.5.6, Rust 1.100.1 | ESP32 ESP-IDF, Xtensa/RISC-V toolchains, Rust and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/esp-idf-dev) | [ESP-IDF and Rust](images/esp-idf-dev/README.md) |
| `ghcr.io/OWNER/embedded-c-dev` | GCC 15, Ceedling 1.2.3 | Portable C/C++, Ceedling, Unity, CMock and GNU Arm tools | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/embedded-c-dev) | [C/C++ build and tests](images/embedded-c-dev/README.md) |
| `ghcr.io/OWNER/embedded-rust-dev` | Rust 1.100.1 | Embedded Rust, native tests and Cortex-M/RISC-V cross-compilation | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/embedded-rust-dev) | [Rust host tests and targets](images/embedded-rust-dev/README.md) |

These images are implemented and independently buildable; stable publication
is repository-wide and maintainer-controlled. The toolchain versions above
are not container release versions. Package pages may show development or
legacy image-specific tags until a unified release is published. The GHCR links
above open this repository's package pages. Set `OWNER` to the lowercase GitHub repository
owner when pulling a published image; forks publish under their own owner and
have different package pages.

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
and any hardware setup. Check that image's GHCR page for available tags; the
example release version may not have been published yet.

From your project directory, pull and start a published development image:

```sh
OWNER=djwinter29-oss
IMAGE=zephyr-dev
TAG=dev
IMAGE_REF="ghcr.io/$OWNER/$IMAGE:$TAG"
docker pull "$IMAGE_REF"
docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  "$IMAGE_REF"
```

Change `IMAGE` and `TAG` to select another image and an available tag from its
package page. `dev` tracks unreleased builds and can move; use a full version
tag or digest in production. Image guides cover tool-specific commands,
hardware access, and host permission details.

## Versions and releases

Push a repository tag such as `v1.2.3` to release **all six images as `1.2.3`**.
The tag is the version source of truth; there are no per-image version files or
toolchain suffixes for new releases. Both architectures of every image are
built and validated, then one protected deployment approval publishes all six
multi-platform tags and creates a GitHub Release with their digests.
Version tags are immutable. `latest` moves only by explicit maintainer action.

| Event | Result |
| --- | --- |
| Push `vMAJOR.MINOR.PATCH` | Builds and stages all images, then approval publishes the shared version and one GitHub Release |
| Push to `main` changing an image | Publishes `dev-<12-char-sha>` and the moving `dev` tag |
| Pull request matching validation paths | Runs lint for matching paths and validates affected images for build, test, or configuration changes. Root README-only changes do not trigger the workflow |
| Manual promotion | Moves `latest` to a validated release |

Unchanged images are rebuilt too. Validated platform images first receive
run-specific `candidate-*` staging tags; these are not stable release references.
The shared version guarantees a common source commit, not byte-identical
rebuilds: OS packages can receive updates. Pin the recorded image digest when
you need the exact artifact. Existing image-scoped tags remain valid but no
longer trigger releases. For release steps, partial-publication recovery and
GHCR configuration, see
[Contributing: Releases](CONTRIBUTING.md#releases).

## Validation and maintenance

Run the image-specific validation command in its guide. CI runs validation on
both native architectures; a README example alone does not imply a remote CI
success.

Static checks (install [Hadolint 2.16.1](https://github.com/hadolint/hadolint/releases/tag/v2.16.1)
and [actionlint 1.7.12](https://github.com/rhysd/actionlint/releases/tag/v1.7.12)):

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

- [GitHub: publishing Docker images](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images)
- [GHCR authentication and visibility](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
