# embedded-rust-dev

Embedded Rust development with native tests and bare-metal cross-compilation.

## Start here

1. [Pull or build the image](#pull-or-build).
2. [Run it with your project](#interactive-development).
3. [Build, test and lint](#build-test-and-lint).
4. [Validate the image](#validation).

**More:** [Environment](#environment) ·
[Limitations](#limitations) ·
[Versioning and references](#versioning-and-references)

## Pull or build

### Pull a published image

Pull the moving development image:

```sh
docker pull ghcr.io/djwinter29-oss/embedded-rust-dev:dev
```

`dev` tracks unreleased builds and can move. For reproducible use, choose a
release tag or digest from the
[GHCR package page](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/embedded-rust-dev).
Forks publish under their own owner.

### Build locally

From the repository root, build for the host's architecture:

```sh
docker buildx build --load \
  --file images/embedded-rust-dev/Dockerfile \
  --build-arg IMAGE_VERSION="dev-$(git rev-parse --short=12 HEAD)" \
  --tag embedded-rust-dev:local .
```

## Environment

### Versions and reproducibility

The [Dockerfile](Dockerfile) declares the digest-pinned official Rust base
image and toolchain components. Host build and debugging tools come from
Debian packages and can change with security updates.

Python development tools are version- and hash-locked in
[requirements.lock](requirements.lock), with direct pins in
[requirements.in](requirements.in). They run from `/opt/venv`, which is on `PATH`
in shells and CI. The installed Python inventory is `/opt/python-packages.txt`.

Toolchains are shared read-only under `/usr/local/rustup`; normal Cargo
caches belong to the `developer` user, not root. Rustup verifies downloaded
toolchain components against its pinned release manifest. Installed toolchain
and OS inventories are in `/opt/rust-toolchain.txt` and `/opt/os-packages.txt`.

The image supports **linux/amd64** and **linux/arm64**, with native CI jobs for
each architecture. Examples use a POSIX shell; on Windows, run them in WSL2.

### Included tools

| Component | Purpose |
| --- | --- |
| Rust and Cargo | Native builds/tests and bare-metal Cortex-M/RISC-V cross-compilation |
| Clippy | Rust linting |
| rustfmt | Rust code formatting |
| LLVM tools | Binary inspection |
| Host C/C++ compiler, pkg-config and OpenSSL development headers | Building native project dependencies |
| `gdb-multiarch` | Debugging tools for supported architectures |
| Ruff, mypy and Pyright | Python linting, formatting and type checking |
| pytest, pytest-timeout and pytest-cov | Python tests, timeouts and coverage |
| Requests, Flask and PyYAML | HTTP clients, diagnostic dashboards and configuration |
| pyserial and hidapi | Serial and USB HID host libraries |
| Hatchling, hatch-vcs and editables | Wheel/editable builds and VCS-based package versioning |
| Playwright and headless Chromium | Browser-based testing |
| Node.js | Distribution-provided runtime for Pyright |

Requests and PyYAML type stubs are included. Chromium lives at
`/opt/ms-playwright`; Firefox, WebKit and desktop browsers are not installed.
Keep projects with incompatible Python pins in separate virtual environments.

Installed bare-metal targets:

- `thumbv6m-none-eabi`: Cortex-M0/M0+/M1.
- `thumbv7m-none-eabi`: Cortex-M3.
- `thumbv7em-none-eabihf`: Cortex-M4F/M7F with hardware floating point.
- `riscv32imac-unknown-none-elf`: RV32IMAC.

## Limitations

This image does not include Zephyr, Ceedling, ESP-IDF, `probe-rs`, board HAL
crates, a firmware linker script or physical probe access. Cross-target tests
compile a `no_std` library; they do not execute bare-metal firmware or validate
hardware. Firmware using C dependencies may need additional cross-compilers or
libraries. Rustup automatic installation is disabled, so projects requesting
another toolchain need a separately maintained image rather than silently
downloading one.

## Interactive development

Set `IMAGE` to a published tag or the local image built above, then run from
your Rust project directory:

```sh
IMAGE=ghcr.io/djwinter29-oss/embedded-rust-dev:dev

docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/app" \
  --workdir /workspaces/app \
  "$IMAGE"
```

The project is mounted at `/workspaces/app`; build output stays on the host.
The default user is `developer` (UID/GID `1000:1000`), without sudo.

## Build, test and lint

Inside the container, for a project with an existing Cargo lockfile:

```sh
cargo test --locked
cargo clippy --locked --all-targets -- -D warnings
cargo fmt --all -- --check
# Requires a no_std crate configured for this target.
cargo build --locked --release --target thumbv7em-none-eabihf
```

For a minimal, dependency-free `no_std` library example, see the repository's
[embedded Rust smoke crate](../../tests/embedded-rust-smoke/). The validation
script builds it for all four installed bare-metal targets.

Initial external crate fetches need network access. Commit `Cargo.lock` and
use `--locked` for reproducibility; use `--offline` after fetching or with
vendored dependencies. The included smoke fixture has no external crates and
runs entirely offline.

For a different host UID, add
`--user "$(id -u):$(id -g)" --env HOME=/tmp --env CARGO_HOME=/tmp/cargo`
to `docker run`. Mount a dedicated writable directory at that Cargo cache path
if dependencies should persist between containers. Do not make shared
toolchains writable or run ordinary projects as root.

## Validation

From the repository root, build the image and run the validation script:

```sh
docker buildx build --load \
  --file images/embedded-rust-dev/Dockerfile \
  --build-arg IMAGE_VERSION="dev-$(git rev-parse --short=12 HEAD)" \
  --tag embedded-rust-dev:local .
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  embedded-rust-dev:local bash /repo/scripts/validate-embedded-rust.sh
```

Validation executes two native CRC-8 tests, runs Clippy with warnings denied,
checks formatting, and produces optimized `no_std` libraries for all four
targets. Shared checks exercise Python dependency consistency, Ruff, mypy,
Pyright and pytest coverage; local HTTP/YAML, serial loopback, HID enumeration,
editable packaging and actual headless Chromium rendering. They do not test
physical HID/serial access. Rust fixtures are copied into a temporary writable
directory.

## Versioning and references

This image shares the repository release version with all other images.
Container tags omit the repository tag's leading `v`. `latest` moves only with
explicit promotion. See the root
[README](../../README.md), [CONTRIBUTING](../../CONTRIBUTING.md) and
[third-party notices](../../docs/THIRD-PARTY-NOTICES.md) for shared guidance.

To update Rust toolchains or Python dependencies, see
[CONTRIBUTING.md: Common development tools](../../CONTRIBUTING.md#common-development-tools)
for Python locks and [CONTRIBUTING.md: Rust toolchain](../../CONTRIBUTING.md#rust-toolchain)
for Rust version updates.

Official references: [Embedded Rust installation](https://docs.rust-embedded.org/book/intro/install.html),
[rustup targets](https://rust-lang.github.io/rustup/cross-compilation.html),
[official Rust Docker images](https://hub.docker.com/_/rust).
