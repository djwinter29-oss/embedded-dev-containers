# embedded-dev-containers

Reusable, independently versioned Docker development environments for embedded
systems. Each image has its own Dockerfile, dependencies and release version;
there is no shared base image coupling otherwise independent toolchains.

## Images

| Image | Configured version | Purpose | Package | Guide |
| --- | --- | --- | --- | --- |
| `ghcr.io/OWNER/zephyr-dev` | `1.1.0-zephyr4.5.0-sdk1.0.1` | Zephyr builds, Ztest, FFF and Twister | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/zephyr-dev) | [Zephyr SDK and usage](images/zephyr-dev/README.md) |
| `ghcr.io/OWNER/pico-dev` | `1.0.0-sdk2.3.0-arm13.3.rel1` | Raspberry Pi Pico SDK, Arm GNU, Rust, picotool, OpenOCD and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/pico-dev) | [Pico SDK, Rust and tools](images/pico-dev/README.md) |
| `ghcr.io/OWNER/stm32-dev` | `1.0.0-arm13.3.rel1-rust1.100.1` | STM32 Arm GNU, ST-LINK, OpenOCD, Rust and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/stm32-dev) | [Arm GNU, ST-LINK and Rust](images/stm32-dev/README.md) |
| `ghcr.io/OWNER/esp-idf-dev` | `1.0.0-idf5.5.6-rust1.100.1` | ESP32 ESP-IDF, Xtensa/RISC-V toolchains, Rust and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/esp-idf-dev) | [ESP-IDF and Rust](images/esp-idf-dev/README.md) |
| `ghcr.io/OWNER/embedded-c-dev` | `1.0.0-gcc15-ceedling1.2.3` | Portable C/C++, Ceedling, Unity, CMock and GNU Arm tools | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/embedded-c-dev) | [C/C++ build and tests](images/embedded-c-dev/README.md) |
| `ghcr.io/OWNER/embedded-rust-dev` | `1.0.0-rust1.100.1` | Embedded Rust, native tests and Cortex-M/RISC-V cross-compilation | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/embedded-rust-dev) | [Rust host tests and targets](images/embedded-rust-dev/README.md) |

These images are implemented and independently releasable; publication is
maintainer-controlled. Adding or changing files does not publish an image. The
versions above come from each image's `version` file; package pages may show
development tags until a stable release is published. The GHCR links above open
this repository's package pages. Set `OWNER` to the lowercase GitHub repository
owner when pulling a published image; forks publish under their own owner and
have different package pages.

Each image guide is the source of truth for its environment, build and run
examples, and image-specific validation. The images target `linux/amd64` and
`linux/arm64`; CI validates each on its native architecture. Linux Docker Engine,
Docker Desktop on macOS (including Apple Silicon), and Docker Desktop/WSL2 on
Windows can run the Linux images. Examples use a POSIX shell; on Windows, use
WSL2.

## Quick start

Choose an image above, then follow its guide for project mounts, run commands,
and any hardware setup. Check that image's GHCR page for available tags; the
configured version in the table may not have a stable release yet.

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

The configured version for each image is shown above and stored in
`images/<image>/version`. A stable release publishes that version and its
`MAJOR.MINOR.PATCH` alias; both are immutable. `latest` moves only by explicit
maintainer action.

| Event | Result |
| --- | --- |
| Stable release for `<image>/v<VERSION>` | Publishes the image's versioned tag and SemVer alias |
| Push to `main` changing an image | Publishes `dev-<12-char-sha>` and the moving `dev` tag |
| Pull request matching validation paths | Runs lint for matching paths and validates affected images for build, test, or configuration changes. Root README-only changes do not trigger the workflow |
| Manual promotion | Moves `latest` to a validated release |

Both native architectures must pass validation before a release or promoted
`latest` is published. Release-event publishing skips tags with no image-input
changes since the previous tag; maintainers can dispatch the workflow for a
validated tag instead. For release steps and GHCR configuration, see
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
