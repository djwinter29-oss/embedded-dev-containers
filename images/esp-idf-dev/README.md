# esp-idf-dev

ESP32-family development environment for C with ESP-IDF and embedded Rust.

## Start here

1. [Pull or build the image](#pull-or-build).
2. [Run it with your project](#interactive-development).
3. [Build firmware](#build-firmware).
4. [Flash a board](#flash-on-linux).
5. [Debug over JTAG](#debug-over-jtag).
6. [Validate the image](#validation).

**More:** [Environment](#environment) ·
[Debug over JTAG](#debug-over-jtag) ·
[Limitations](#limitations) ·
[Versioning and references](#versioning-and-references)

## Pull or build

### Pull a published image

After a stable release has been published, pull its versioned tag:

```sh
OWNER=djwinter29-oss
VERSION=1.2.3  # Example: choose an available repository release.
IMAGE="ghcr.io/$OWNER/esp-idf-dev:$VERSION"
docker pull "$IMAGE"
```

Check the [GHCR package page](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/esp-idf-dev)
for available tags. Forks publish under their own owner.

### Build locally

From the repository root, build for the host's architecture:

```sh
docker buildx build --load \
  --file images/esp-idf-dev/Dockerfile \
  --build-arg IMAGE_VERSION="dev-$(git rev-parse --short=12 HEAD)" \
  --tag esp-idf-dev:local .
```

The build uses GitHub's API when installing the Xtensa Rust toolchain. If
anonymous API limits interrupt a build, set `GITHUB_TOKEN` in your shell and
pass it through BuildKit's secret mechanism:

```sh
docker buildx build --load \
  --secret id=github_token,env=GITHUB_TOKEN \
  --file images/esp-idf-dev/Dockerfile \
  --build-arg IMAGE_VERSION="dev-$(git rev-parse --short=12 HEAD)" \
  --tag esp-idf-dev:local .
```

## Environment

### Versions and reproducibility

| Component | Selected version |
| --- | --- |
| OS | Ubuntu 26.04, multi-platform base digest pinned in the Dockerfile |
| ESP-IDF | 5.5.6 at `/opt/esp-idf` (`IDF_PATH`) |
| IDF targets | esp32, esp32s2, esp32s3, esp32c3 and esp32c6 |
| IDF tools | Xtensa/RISC-V GCC, GDB, OpenOCD and esptool installed under `/opt/esp-tools` |
| Rust | 1.100.1 with RISC-V targets; Xtensa `esp` toolchain 1.100.0.0 via espup 0.19.0 |
| Ceedling | 1.2.3 |
| Python tools | pytest, pyserial, pytest-timeout and ruff; version- and hash-locked |

Python package pins are in [requirements.lock](requirements.lock). ESP-IDF
installs its own Python environment from Espressif's constraint files; those
dependencies are not hash-locked by this image. `/opt/python-packages.txt`
lists the image's separate Python tools, not ESP-IDF's environment. OS package
inventories, Ruby gem versions and installed Rust toolchains are recorded in
`/opt/os-packages.txt`, `/opt/ruby-packages.txt` and
`/opt/rust-toolchain.txt`. Use a published image digest when exact reuse matters.

Native container platforms are **linux/amd64** and **linux/arm64**. CI validates
each architecture on its own runner. Examples use a POSIX shell; on Windows,
run them in WSL2. Hardware access instructions below assume Linux Docker Engine.

### Included tools

- ESP-IDF and its compiler, debugger, OpenOCD, esptool and Python environment.
- Rust stable RISC-V toolchains and the Xtensa Rust toolchain installed by
  espup, plus clippy, rustfmt and llvm-tools.
- Ceedling and the hash-locked Python test tools.

## Limitations

The image includes toolchains for the targets listed above, but no physical
boards. Hardware flashing and USB/serial access are not exercised by image
validation. ESP-IDF's Python dependencies follow Espressif's constraints
rather than this image's hash-locked Python requirements.

## Interactive development

Set `IMAGE` to a published tag or the local image built above, then run from
your project directory:

```sh
IMAGE=ghcr.io/OWNER/esp-idf-dev:VERSION

docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  "$IMAGE"
```

The project and build output stay on the host. The container runs as the
non-root `developer` user (UID/GID `1000:1000`). Keep that user when working
with Cargo: other UIDs cannot write to its Cargo cache.

## Build firmware

Run these commands inside the container from an ESP-IDF project directory:

```sh
. "$IDF_PATH/export.sh"
idf.py set-target esp32s3
idf.py build
```

Replace `esp32s3` with the target matching your board from the supported
targets listed above. Set the target before building; changing it later
reconfigures the project's build.

For Xtensa Rust builds, use the `esp` toolchain:

```sh
cargo +esp build -Zbuild-std=core --target xtensa-esp32s3-none-elf
```

Do not source `/opt/export-esp.sh` before `export.sh`; keep IDF's compiler
first on `PATH`, because espup's newer GCC fails IDF's version check.

## Flash on Linux

Pass the serial device and its group to Docker, then run `idf.py flash` inside
the container. Replace `/dev/ttyUSB0` if your board uses another port:

```sh
IMAGE=ghcr.io/OWNER/esp-idf-dev:VERSION
DEVICE=/dev/ttyUSB0

docker run --rm -it --init \
  --device "$DEVICE" \
  --group-add "$(stat -c '%g' "$DEVICE")" \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  "$IMAGE"
```

Inside the container, source the ESP-IDF environment, flash the project and
open its serial monitor:

```sh
. "$IDF_PATH/export.sh"
idf.py -p /dev/ttyUSB0 flash monitor
```

Install the board's serial udev rules on the host and ensure the container
user can access the device. Press `Ctrl+]` to exit the monitor. Docker Desktop
may need additional USB passthrough tooling.

## Debug over JTAG

This example uses the built-in USB Serial/JTAG interface on an ESP32-S3 board.
The project must already be configured for `esp32s3` and built. Find the JTAG
USB device on the host with `lsusb`, then pass its specific device node to the
container:

```sh
IMAGE=ghcr.io/OWNER/esp-idf-dev:VERSION
JTAG_DEVICE=/dev/bus/usb/001/004

docker run --rm -it --init \
  --device "$JTAG_DEVICE" \
  --group-add "$(stat -c '%g' "$JTAG_DEVICE")" \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  "$IMAGE"
```

In the container, source ESP-IDF's environment and start OpenOCD with GDB:

```sh
. "$IDF_PATH/export.sh"
idf.py openocd gdb
```

For ESP32-S3, ESP-IDF uses its built-in USB JTAG board configuration by
default. Other chips and external JTAG adapters may need a different
OpenOCD configuration and USB device node. See the
[ESP-IDF 5.5 JTAG debugging guide](https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32s3/api-guides/jtag-debugging/using-debugger.html)
for adapter setup and configuration options.

For a second configuration example, an ESP32-WROVER-KIT uses its onboard FTDI
JTAG interface. Build the project for `esp32`, pass the kit's JTAG USB device
node as `JTAG_DEVICE` in the Docker command above, then start OpenOCD and GDB
with the kit's board configuration:

```sh
idf.py --openocd-commands="-f board/esp32-wrover-kit-3.3v.cfg" openocd gdb
```

That board configuration selects the FTDI interface and ESP32 target. For
other boards or external adapters, choose a matching board configuration or
set `--openocd-commands` as described in the
[ESP-IDF 5.5 ESP32 JTAG guide](https://docs.espressif.com/projects/esp-idf/en/v5.5/api-guides/jtag-debugging/using-debugger.html).

## Validation

From the repository root, build the image and run the validation script:

```sh
docker buildx build --load \
  --file images/esp-idf-dev/Dockerfile \
  --build-arg IMAGE_VERSION="dev-$(git rev-parse --short=12 HEAD)" \
  --tag esp-idf-dev:local .
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  esp-idf-dev:local bash /repo/scripts/validate-esp-idf.sh
```

Validation builds a hello-world IDF app for esp32, esp32s3 and esp32c3; builds
Rust for Xtensa and RISC-V; and runs Ceedling and pytest. It does not flash a
board or test serial access. The image is large (about 7.6 GB on ARM64).

## Versioning and references

This image shares the repository release version: `v1.2.3` publishes it as
`esp-idf-dev:1.2.3` alongside all other images. See the root
[README](../../README.md) for shared release policy,
[CONTRIBUTING](../../CONTRIBUTING.md) for maintenance guidance, and
[third-party notices](../../docs/THIRD-PARTY-NOTICES.md) for redistribution
details.

- [ESP-IDF 5.5 documentation](https://docs.espressif.com/projects/esp-idf/en/v5.5.6/esp32/index.html)
- [ESP-IDF build system](https://docs.espressif.com/projects/esp-idf/en/v5.5.6/esp32/api-guides/build-system.html)
