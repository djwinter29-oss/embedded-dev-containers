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

Use a versioned tag after the image has been released:

```sh
# Set this to the lowercase owner of your GitHub repository.
OWNER=djwinter29-oss
VERSION=1.2.3  # Example: choose an available repository release.
IMAGE="ghcr.io/$OWNER/zephyr-dev:$VERSION"
docker pull "$IMAGE"
```

Public GHCR packages can be pulled anonymously after their visibility is set to
public. `latest` exists only after explicit promotion; prefer the versioned tag
or `ghcr.io/OWNER/zephyr-dev@sha256:...` for locked CI builds.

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

| Component | Selected version |
| --- | --- |
| OS | Ubuntu 26.04, multi-platform base digest pinned in the Dockerfile |
| Zephyr | 4.5.0, commit `41d10b59730406bbab4ca9f1fbbe9e96aafb4966` |
| Zephyr SDK | 1.0.1, checksum-verified upstream distributions |
| SDK GNU compiler | GCC 14.3.0 (Arm, RISC-V, x86 and Espressif Xtensa ESP32/S2/S3 toolchains) |
| esptool | 5.7.0 (hash-locked; used by `west flash` for ESP32 boards) |
| hal_espressif | Zephyr 4.5.0 manifest revision `cc81db00233af6020f2fea9fbb0d0098fb3d0d86` (no binary blobs) |
| west | 1.5.0 |
| CMake | 3.31.10 |
| Ninja | 1.13.2 |
| Python | Ubuntu's 3.14 series; security patch versions follow Ubuntu |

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

- SDK Arm, RISC-V, x86 and Espressif Xtensa cross-compilers, SDK QEMU and
  OpenOCD host tools.
- Git, host C/C++ compilers, Python virtual environment, CMake, Ninja,
  devicetree tools and Zephyr's base/build-test/run-test Python dependencies.
- A source workspace at `/opt/zephyrproject`, with Zephyr, CMSIS/CMSIS 6,
  Nordic and STM32 HALs pinned by Zephyr's manifest. The resolved upstream
  manifest (also listing optional, unfetched projects) is recorded in
  `/opt/zephyrproject/west-resolved.yml`.
- Ztest and FFF from Zephyr itself, driven by Twister; **no Ceedling**.
- Non-root `developer` user (UID/GID `1000:1000`), no sudo, working directory
  `/workspaces`. The Python environment is on `PATH` in both shells and CI.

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

```sh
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
container, then run west inside that workspace. Keep it on Zephyr 4.5.0; other
Zephyr releases need their own validated Python/SDK dependency set.

## GitHub Actions consumers

After publishing, a downstream repository can use this in a job:

```yaml
jobs:
  build:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Build with the development image
        env:
          IMAGE: ghcr.io/OWNER/zephyr-dev:1.2.3 # Choose an available repository release.
        run: |
          docker run --rm --init \
            --user "$(id -u):$(id -g)" \
            --env HOME=/tmp --env XDG_CACHE_HOME=/tmp \
            --mount "type=bind,source=$GITHUB_WORKSPACE,target=/workspaces/app" \
            --workdir /workspaces/app \
            "$IMAGE" west build -p always -b qemu_cortex_m3 . -d build
```

Replace `OWNER` or use your organization's configured image reference. Pin the
image digest in production CI. Using `docker run` explicitly avoids the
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
`native_sim` and QEMU. It rejects skipped-only Twister runs. `VALIDATION_JOBS`
defaults to 2 for modest hosts. CI runs the same script on both native
architectures.

## Versioning and references

This image shares the repository release version: `v1.2.3` publishes it as
`zephyr-dev:1.2.3` alongside all other images. See the root
[README](../../README.md) for shared release policy,
[contributing](../../CONTRIBUTING.md) for maintenance guidance, and
[third-party notices](../../docs/THIRD-PARTY-NOTICES.md) for redistribution details.

- [Zephyr 4.5.0 getting started](https://docs.zephyrproject.org/4.5.0/develop/getting_started/index.html)
- [SDK 1.0.1 installation and compatibility](https://docs.zephyrproject.org/4.5.0/develop/toolchains/zephyr_sdk.html)
- [Native simulator](https://docs.zephyrproject.org/4.5.0/boards/native/native_sim/doc/index.html)
- [Ztest](https://docs.zephyrproject.org/4.5.0/develop/test/ztest.html)
- [Twister](https://docs.zephyrproject.org/4.5.0/develop/twister/index.html)
