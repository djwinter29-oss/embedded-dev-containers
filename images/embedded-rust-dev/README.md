# embedded-rust-dev

Embedded Rust development with native tests and bare-metal cross-compilation.
Published name: `ghcr.io/OWNER/embedded-rust-dev`.
Image platforms: `linux/amd64` and `linux/arm64`, with native CI jobs for each.

## Environment

| Component | Version / policy |
| --- | --- |
| Base | Official `rust:1.100.1-slim-bookworm`, multi-platform digest pinned |
| rustc / Cargo | 1.100.1 / 1.100.1 |
| Clippy / rustfmt | Components from the same pinned toolchain |
| LLVM tools | `llvm-tools` component from the same pinned toolchain |
| Host compiler, GDB, OpenSSL development headers, pkg-config | Debian 12 packages; security updates follow Debian |

Installed bare-metal targets:

- `thumbv6m-none-eabi`: Cortex-M0/M0+/M1.
- `thumbv7m-none-eabi`: Cortex-M3.
- `thumbv7em-none-eabihf`: Cortex-M4F/M7F with hardware floating point.
- `riscv32imac-unknown-none-elf`: RV32IMAC.

Toolchains are shared read-only under `/usr/local/rustup`. Normal Cargo caches
belong to the developer, not root. Rustup verifies downloaded toolchain components
against its pinned release manifest. Installed toolchain and OS inventories are
in `/opt/rust-toolchain.txt` and `/opt/os-packages.txt`.

Not included: Zephyr, Ceedling, ESP-IDF, `probe-rs`, board HAL crates, a firmware
linker script or physical probe access. Cross-target tests here **compile** a
`no_std` library; they do not execute bare-metal firmware or validate hardware.
Firmware using C dependencies may need additional cross-C toolchains/libraries.
Rustup automatic installation is disabled; projects requesting another toolchain
must use a separately maintained image rather than silently downloading one.

## Build and run

From the repository root:

```sh
docker buildx build --load -f images/embedded-rust-dev/Dockerfile \
  --build-arg IMAGE_VERSION="$(cat images/embedded-rust-dev/version)" \
  -t embedded-rust-dev:local .
```

Or, after the first release:

```sh
OWNER=djwinter29-oss
docker pull "ghcr.io/$OWNER/embedded-rust-dev:1.0.0-rust1.100.1"
```

From your Rust project directory:

```sh
IMAGE=embedded-rust-dev:local
docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/app" \
  --workdir /workspaces/app "$IMAGE"
```

Inside the container, for a project with an existing Cargo lock:

```sh
cargo test --locked
cargo clippy --locked --all-targets -- -D warnings
cargo fmt --all -- --check
# Requires a no_std crate configured for this target.
cargo build --locked --release --target thumbv7em-none-eabihf
```

Initial external crate fetches need network access. Commit `Cargo.lock` and use
`--locked` for reproducibility; use `--offline` after fetching or with vendored
dependencies. The included smoke fixture has no external crates and runs
entirely offline.

The default user is `developer`, UID/GID `1000:1000`, without sudo. For a different
host UID add `--user "$(id -u):$(id -g)" --env HOME=/tmp
--env CARGO_HOME=/tmp/cargo` to `docker run`. Mount a dedicated writable directory
at that Cargo cache path if dependencies should persist between containers.
Do not make shared toolchains writable or build ordinary projects as root.

## Validation and release

From the repository root:

```sh
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  embedded-rust-dev:local bash /repo/scripts/validate-embedded-rust.sh
```

Validation executes two native CRC-8 tests, runs Clippy with warnings denied,
checks formatting, and produces optimized `no_std` libraries for all four targets.
It copies fixtures into a temporary writable directory.

Release tag: `embedded-rust-dev/v1.0.0-rust1.100.1`. Use **Publish images**;
`latest` moves only with manual promotion. See
[contributing](../../CONTRIBUTING.md) and
[third-party notices](../../docs/THIRD-PARTY-NOTICES.md).

Official references: [Embedded Rust installation](https://docs.rust-embedded.org/book/intro/install.html),
[rustup targets](https://rust-lang.github.io/rustup/cross-compilation.html),
[official Rust Docker images](https://hub.docker.com/_/rust).
