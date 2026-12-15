# zephyr-dev

Zephyr development environment for local builds and CI, with Ztest, FFF,
Twister, QEMU and SDK cross-compilers.

## Start here

1. [Pull or build the image](#pull-or-build).
2. [Run it with your project](#interactive-development-and-bind-mounts).
3. [Build a sample](#build-zephyr-samples).
4. [Validate the image](#validation).

**More:** [Environment](#environment) · [ESP32](#esp32-family) ·
[Ztest and Twister](#ztest-fff-and-twister) ·
[Additional modules](#additional-modules) ·
[GitHub Actions](#github-actions-consumers) ·
[Versioning and references](#versioning-and-references)

## Pull or build

### Pull a published image

Pull the moving development image:

```sh
docker pull ghcr.io/djwinter29-oss/zephyr-dev:dev
```

Public GHCR packages can be pulled anonymously after their visibility is set to
public. `dev` tracks unreleased builds and can move. For reproducible CI, choose
a release tag or digest from the
[GHCR package page](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/zephyr-dev).
`latest` exists only after explicit promotion.

### Build locally

Build from the repository root if you do not want to pull from GHCR:

```sh
docker buildx build --load \
  --file images/zephyr-dev/Dockerfile \
  --build-arg IMAGE_VERSION="dev-$(git rev-parse --short=12 HEAD)" \
  --build-arg SOURCE_URL="https://github.com/$(gh repo view --json nameWithOwner --jq .nameWithOwner)" \
  --build-arg VCS_REF="$(git rev-parse HEAD)" \
  --build-arg BUILD_DATE="$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  --tag zephyr-dev:local .
IMAGE=zephyr-dev:local
```

The `gh` command is only for local source metadata; if unavailable, supply your
repository URL directly. Use `--no-cache --pull` for a security refresh.
Downloads and extraction require several GB of disk; allow at least 15 GB free
for an initial build and its cache.

## Environment

### Versions and reproducibility

The [Dockerfile](Dockerfile) is the source of truth for the base image,
Zephyr revision, SDK release and build-tool pins. SDK distributions are
checksum-verified; Zephyr's manifest pins its modules, including `hal_espressif`.

All Python application dependencies are version- and hash-locked in
[requirements.lock](requirements.lock). Host GCC, devicetree compiler and other
OS packages follow Ubuntu security updates. Their exact installed versions are
recorded in `/opt/os-packages.txt`; Python versions are recorded in
`/opt/python-packages.txt`. A clean rebuild is not promised to be bit-for-bit
identical: use a published image **digest** when exact reuse matters.

### Supported platforms

Native container platforms: **linux/amd64** and **linux/arm64**. CI validates
each on its own GitHub-hosted runner. Linux Docker Engine, Docker Desktop on
macOS (including Apple Silicon), and Docker Desktop/WSL2 on Windows can run the
Linux image. Examples use a POSIX shell; on Windows, run them in WSL2.
Cross-running an AMD64 container on ARM64 is not the supported test path.

### Included tools and workspace

| Component | Purpose |
| --- | --- |
| Zephyr | RTOS workspace with manifest-selected CMSIS, Nordic and STM32 HALs |
| Zephyr SDK | Arm, RISC-V, x86 and Espressif Xtensa cross-compilation |
| west, CMake and Ninja | Workspace management, build configuration and compilation |
| Ztest, FFF and Twister | Unit testing, fakes and test orchestration from the bundled Zephyr tree |
| SDK QEMU | Emulated target execution and testing |
| SDK OpenOCD and esptool | Debugging and flashing tools for supported targets |
| Git, host C/C++ compilers, Python and devicetree tools | Host builds and Zephyr development/test dependencies |
| gcov, LCOV and gcovr | Native C coverage capture and HTML/JSON reports |
| clang-format | C/C++ formatting |
| clang-tidy and cppcheck | C/C++ static analysis |
| Ruff, mypy and Pyright | Python linting, formatting and type checking |
| pytest, pytest-timeout and pytest-cov | Python tests, timeouts and coverage |
| Requests, Flask and PyYAML | HTTP clients, diagnostic dashboards and configuration |
| pyserial and hidapi | Serial and USB HID host libraries |
| Hatchling, hatch-vcs and editables | Wheel/editable builds and VCS-based package versioning |
| Playwright and headless Chromium | Browser-based testing |
| Node.js | Distribution-provided runtime for Pyright |

The source workspace is at `/opt/zephyrproject`. Its resolved upstream manifest
(also listing optional, unfetched projects) is recorded in
`/opt/zephyrproject/west-resolved.yml`. **Ceedling is not included.**

The non-root `developer` user (UID/GID `1000:1000`) has no sudo and starts in
`/workspaces`. The Python virtual environment is on `PATH` in both shells and CI.
Requests and PyYAML type stubs are included. Chromium lives at
`/opt/ms-playwright`; Firefox, WebKit and desktop browsers are not installed.
Keep projects with incompatible Python pins in separate virtual environments.

Use host `gcov` for host GCC output, and the SDK's matching
`<toolchain>-gcov` for SDK-generated coverage data. The common coverage
smoke test validates native C, not coverage collection from Zephyr boards.

### Limitations

The image does not include every vendor HAL or SDK architecture (such as other
Xtensa DSP cores), Espressif's Wi-Fi/Bluetooth binary blobs, proprietary probe
tools, physical boards, or a USB/udev service. Some applications need extra
manifest modules or host utilities. The included toolchains support many, but
not all, Zephyr boards. See [Additional modules](#additional-modules).

## ESP32 family

The image includes:

- Xtensa toolchains for ESP32, ESP32-S2 and ESP32-S3.
- The RISC-V toolchain used by ESP32-C3/C6/H2.
- The `hal_espressif` module and `esptool`.

Validation builds Hello World for `esp32_devkitc/esp32/procpu`,
`esp32s2_devkitc/esp32s2`, `esp32s3_devkitc/esp32s3/procpu` and
`esp32c3_devkitm`. Flashing and running on hardware have not been validated.
Wi-Fi and Bluetooth require Espressif's proprietary binary blobs, which are
not bundled. To use them, fetch the blobs in your workspace with
`west blobs fetch hal_espressif` after reviewing their licence.

```sh
west build -p always -b esp32s3_devkitc/esp32s3/procpu \
  "$ZEPHYR_BASE/samples/hello_world" -d build/hello-esp32s3
# Flash from Linux by passing the serial device into the container, for example:
#   docker run --rm -it --device /dev/ttyUSB0 ... zephyr-dev
west flash -d build/hello-esp32s3 --esp-device /dev/ttyUSB0
```

The container user must be allowed to open the device (for example, `--group-add`
with the host's `dialout` GID). USB passthrough is not supported on Docker
Desktop for macOS/Windows without extra tooling.

## Interactive development and bind mounts

Set `IMAGE` to the published image below, or to `zephyr-dev:local` if you built
locally:

```sh
IMAGE=ghcr.io/djwinter29-oss/zephyr-dev:dev

docker run --rm -it --init "$IMAGE"

# Run from your application directory on the host.
docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/app" \
  --workdir /workspaces/app \
  "$IMAGE"
```

The mount overlays only your application, not the preinstalled Zephyr workspace.
Build output persists in your host project. On Linux, the default UID/GID must
be able to write to the mount. For a different host UID/GID, use:

```sh
docker run --rm -it --init \
  --user "$(id -u):$(id -g)" \
  --env HOME=/tmp --env XDG_CACHE_HOME=/tmp \
  --mount "type=bind,source=$PWD,target=/workspaces/app" \
  --workdir /workspaces/app "$IMAGE"
```

This arbitrary-UID mode can read the bundled workspace and SDK, but cannot
update their files. Do not solve permissions by running ordinary builds as root
or by making host source directories world-writable.

### Build Zephyr samples

Inside the container:

```sh
west --version
cmake --version
ninja --version
cat "$ZEPHYR_SDK_INSTALL_DIR/sdk_version"

# 64-bit native simulator works on both supported host architectures.
west build -p always -b native_sim/native/64 \
  "$ZEPHYR_BASE/samples/hello_world" -d build/hello-native
./build/hello-native/zephyr/zephyr.exe
# Hello World prints then idles; press Ctrl+C to exit.

# Arm and RISC-V sample builds; no physical board needed.
west build -p always -b qemu_cortex_m3 \
  "$ZEPHYR_BASE/samples/hello_world" -d build/hello-arm
west build -p always -b qemu_riscv32 \
  "$ZEPHYR_BASE/samples/hello_world" -d build/hello-riscv

# Run the Arm build in the SDK's QEMU (Ctrl+A, then X exits QEMU).
west build -d build/hello-arm -t run

# A bind-mounted Zephyr application:
west build -p always -b qemu_cortex_m3 /workspaces/app -d build/app
```

`-p always` removes the selected build directory's previous build. Keep
separate build directories for different targets. Use `west boards` to list
names; a board may still need modules not bundled here. The default 32-bit
`native_sim` is supported on AMD64 through multilib; use `native_sim/native/64`
on ARM64.

### Ztest, FFF and Twister

From the repository root:

```sh
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  "$IMAGE" bash -c '
    python "$ZEPHYR_BASE/scripts/twister" \
      -T /repo/tests/zephyr-smoke \
      -p native_sim/native/64 -p qemu_cortex_m3/ti_lm3s6965 \
      --integration --inline-logs --jobs 2 \
      --outdir /tmp/twister-out
  '
```

The representative suite executes Ztest assertions against FFF fakes on the
native simulator and on Arm QEMU. Twister builds, runs and reports each
configuration; `-p` selects platforms, `-T` selects tests. No board flashing is
involved. In an interactive container with your own tests:

```sh
python "$ZEPHYR_BASE/scripts/twister" \
  -T /workspaces/app/tests -p native_sim/native/64 \
  --inline-logs --jobs 2 --outdir /workspaces/app/twister-out
```

Twister writes JSON, JUnit XML and logs to its output directory. Reports under
`/tmp` disappear when a `--rm` container exits; use a writable bind-mounted
output directory to retain them.

## Additional modules

As the default developer user, fetch an additional project from the pinned
manifest when needed (network required):

```sh
cd /opt/zephyrproject
west update --narrow -o=--depth=1 mbedtls
```

Changes to this workspace are container-local unless persisted. For repeatable
team use, add required modules to a derived image or maintain a bind-mounted
west workspace. For your own complete workspace at `/workspaces/project`,
explicitly set `ZEPHYR_BASE=/workspaces/project/zephyr` when running the
container, then run west inside that workspace. Use the bundled Zephyr revision
declared in the [Dockerfile](Dockerfile); other revisions need their own
validated Python/SDK dependency set.

## GitHub Actions consumers

After publishing, a downstream repository can add this step to a Linux job
with Docker available, after checking out its project:

```yaml
- name: Build with the development image
  env:
    IMAGE: ghcr.io/djwinter29-oss/zephyr-dev:VERSION
  run: |
    docker run --rm --init \
      --user "$(id -u):$(id -g)" \
      --env HOME=/tmp --env XDG_CACHE_HOME=/tmp \
      --mount "type=bind,source=$GITHUB_WORKSPACE,target=/workspaces/app" \
      --workdir /workspaces/app \
      "$IMAGE" west build -p always -b qemu_cortex_m3 . -d build
```

Replace `VERSION` with an available release tag, or use your organization's
configured image reference. Pin the image
digest in production CI. Using `docker run` explicitly avoids the
root-user and filesystem assumptions of Actions job-level containers.

## Validation

From the repository root after building the image:

```sh
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  zephyr-dev:local bash /repo/scripts/validate-zephyr.sh
```

The script verifies non-root operation, versions/toolchain availability, Python
dependency consistency, native Hello World execution, Arm, RISC-V and ESP32/
S2/S3/C3 builds, and two Ztest/FFF test cases actually executed on both
`native_sim` and QEMU. Shared checks exercise Python analysis, tests/coverage,
local HTTP/YAML, serial loopback, HID enumeration, editable packaging and actual
headless Chromium rendering. Native C checks exercise formatting, static
analysis and coverage reports; they do not collect target-board coverage.
Physical HID/serial access is not tested.
It rejects skipped-only Twister runs. `VALIDATION_JOBS`
defaults to 2 for modest hosts. CI runs the same script on both native
architectures.

## Versioning and references

This image shares the repository release version with all other images.
Container tags omit the repository tag's leading `v`. See the root
[README](../../README.md) for shared release policy,
[contributing](../../CONTRIBUTING.md) for maintenance guidance, and
[third-party notices](../../docs/THIRD-PARTY-NOTICES.md) for redistribution details.

To update Zephyr's Python dependencies, see
[CONTRIBUTING.md: Zephyr Python dependencies](../../CONTRIBUTING.md#zephyr-python-dependencies).

- [Zephyr getting started](https://docs.zephyrproject.org/latest/develop/getting_started/index.html)
- [SDK installation and compatibility](https://docs.zephyrproject.org/latest/develop/toolchains/zephyr_sdk.html)
- [Native simulator](https://docs.zephyrproject.org/latest/boards/native/native_sim/doc/index.html)
- [Ztest](https://docs.zephyrproject.org/latest/develop/test/ztest.html)
- [Twister](https://docs.zephyrproject.org/latest/develop/twister/index.html)
