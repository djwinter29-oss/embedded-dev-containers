# pico-dev

Development environment for Raspberry Pi Pico boards using RP2040 or RP2350.

## Start here

1. [Pull or build the image](#pull-or-build).
2. [Run it with your project](#interactive-development).
3. [Build a sample application](#build-firmware).
4. [Flash it to a board](#hardware-access).
5. [Debug over SWD](#debug-over-swd).
6. [Validate the image](#validation).

**More:** [Environment](#environment) ·
[Hardware access](#hardware-access) ·
[Debug over SWD](#debug-over-swd) ·
[Limitations](#limitations) ·
[Versioning and references](#versioning-and-references)

## Pull or build

### Pull a published image

Pull the moving development image:

```sh
docker pull ghcr.io/djwinter29-oss/pico-dev:dev
```

`dev` tracks unreleased builds and can move. For reproducible use, choose a
release tag or digest from the
[GHCR package page](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/pico-dev).
Forks publish under their own owner.

### Build locally

From the repository root, build for the host's architecture:

```sh
docker buildx build --load \
  --file images/pico-dev/Dockerfile \
  --build-arg IMAGE_VERSION="dev-$(git rev-parse --short=12 HEAD)" \
  --tag pico-dev:local .
```

## Environment

### Versions and reproducibility

The [Dockerfile](Dockerfile) declares the base image, Pico SDK, Arm GNU,
picotool, OpenOCD, Rust and Ceedling pins. The SDK and its submodules are
installed at `/opt/pico-sdk` (`PICO_SDK_PATH`). The
[Gemfile.lock](Gemfile.lock) records Ruby dependencies.

Tool archives are checksum-verified. Python package pins are in
[requirements.lock](requirements.lock). OS and Python package inventories,
Ruby gem versions and installed Rust toolchains are recorded in
`/opt/os-packages.txt`, `/opt/python-packages.txt`, `/opt/ruby-packages.txt`
and `/opt/rust-toolchain.txt`. Ubuntu packages receive security updates on
clean rebuilds; use a published image digest when exact reuse matters.

Native container platforms are **linux/amd64** and **linux/arm64**. CI validates
each architecture on its own runner. Examples use a POSIX shell; on Windows,
run them in WSL2.

### Included tools

| Component | Purpose |
| --- | --- |
| Pico SDK and submodules | Firmware libraries and board support for RP2040/RP2350 |
| Arm GNU Toolchain | Arm firmware cross-compilation |
| CMake and Ninja | Build configuration and compilation |
| picotool | Pico device inspection and firmware loading |
| Raspberry Pi OpenOCD | SWD debugging for RP2040/RP2350 |
| Rust and Cargo | Cross-compilation for Cortex-M0+, Cortex-M33 and Hazard3 RISC-V |
| Clippy, rustfmt and LLVM tools | Rust linting, formatting and binary inspection |
| Ceedling, Unity and CMock | Native C unit testing and mock generation |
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

Common Python tools run from `/opt/venv`; Requests and PyYAML type stubs are
included. Chromium lives at `/opt/ms-playwright`; Firefox, WebKit and desktop
browsers are not installed. Keep projects with incompatible Python pins in
separate virtual environments.

Use host `gcov` for host GCC output and `arm-none-eabi-gcov` for Arm GNU output.
Collecting coverage data from firmware requires project/target-specific support;
the shared coverage smoke test exercises native C only.

## Limitations

The image does not include `probe-rs`, `elf2uf2-rs`, physical boards or
proprietary tools. Hardware flashing is not exercised by image validation.

## Interactive development

Set `IMAGE` to a published tag or the local image built above, then run from
your project directory:

```sh
IMAGE=ghcr.io/djwinter29-oss/pico-dev:dev

docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  "$IMAGE"
```

The project and build output stay on the host. The container runs as the
non-root `developer` user (UID/GID `1000:1000`); on Linux, ensure it can write
to the mounted project directory.

## Build firmware

To try the toolchain before using your own project, build the included
[Pico smoke project](../../tests/pico-smoke/) from the repository root. This
example uses the local image; if you pulled from GHCR, set `IMAGE` to that tag.

```sh
IMAGE=pico-dev:local

docker run --rm \
  --mount "type=bind,source=$PWD,target=/repo" \
  --workdir /repo \
  "$IMAGE" bash -c '
    cmake -S /repo/tests/pico-smoke -B /repo/build/pico -G Ninja \
      -DPICO_BOARD=pico -DPICO_PLATFORM=rp2040 &&
    cmake --build /repo/build/pico
  '
```

The build produces `build/pico/pico_smoke.uf2` on the host. For your own Pico
SDK project, run its CMake build inside the container and use a separate build
directory for each board:

```sh
cmake -S . -B build-pico -G Ninja -DPICO_BOARD=pico
cmake --build build-pico

cmake -S . -B build-pico2 -G Ninja -DPICO_BOARD=pico2
cmake --build build-pico2
```

The project must include its Pico SDK CMake setup. The SDK itself is bundled
and exposed through `PICO_SDK_PATH`.

To build the included smoke project for a Pico 2 (RP2350), use a separate
build directory and select the RP2350 secure Arm platform:

```sh
IMAGE=pico-dev:local

docker run --rm \
  --mount "type=bind,source=$PWD,target=/repo" \
  --workdir /repo \
  "$IMAGE" bash -c '
    cmake -S /repo/tests/pico-smoke -B /repo/build/pico2 -G Ninja \
      -DPICO_BOARD=pico2 -DPICO_PLATFORM=rp2350-arm-s &&
    cmake --build /repo/build/pico2
  '
```

This produces `build/pico2/pico_smoke.uf2` and
`build/pico2/pico_smoke.elf` on the host.

## Hardware access

For Linux Docker Engine, put the board in BOOTSEL mode and pass its USB device
node to Docker. If `lsusb` reports Bus 001 Device 004, use
`/dev/bus/usb/001/004` below. Install the Raspberry Pi udev rules on the host;
the example adds the device's group so the non-root container user can access
it. USB paths can change when the board resets. `/dev/bus/usb` itself is a
directory and cannot be passed with `--device`.

For Linux picotool access, install the upstream
[picotool udev rule](https://github.com/raspberrypi/picotool/blob/master/udev/60-picotool.rules)
on the host using the project's
[Linux udev instructions](https://github.com/raspberrypi/picotool/blob/master/BUILDING.md).

Flash and run the sample built above:

```sh
IMAGE=pico-dev:local
DEVICE=/dev/bus/usb/001/004

docker run --rm --init \
  --device "$DEVICE" \
  --group-add "$(stat -c '%g' "$DEVICE")" \
  --mount "type=bind,source=$PWD,target=/repo" \
  --workdir /repo \
  "$IMAGE" picotool load -x /repo/build/pico/pico_smoke.uf2
```

For Pico 2, build the RP2350 smoke project as described in
[Build firmware](#build-firmware), then use
`/repo/build/pico2/pico_smoke.uf2` as the `picotool` input.

### Serial access

When the board is running firmware that exposes USB CDC serial, pass its
serial device node to a separate interactive container. Add the node's group
so the non-root container user can open it:

```sh
IMAGE=pico-dev:local
SERIAL=/dev/ttyACM0

docker run --rm -it --init \
  --device "$SERIAL" \
  --group-add "$(stat -c '%g' "$SERIAL")" \
  --env "SERIAL=$SERIAL" \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  "$IMAGE"
```

In the container, open a serial terminal with pySerial. Replace the baud rate
with the one configured by your firmware:

```sh
python3 -m serial.tools.miniterm "$SERIAL" 115200
```

Press `Ctrl+]` to exit miniterm.

The included Pico smoke project only blinks the LED; it does not print serial
output. To try the monitor with a USB-CDC application, see Raspberry Pi's
[hello_usb example](https://github.com/raspberrypi/pico-examples/tree/master/hello_world/usb),
which enables USB stdio and periodically prints a message.

The device name can change when the board reconnects. Docker Desktop may need
additional USB passthrough tooling.

## Debug over SWD

The image includes Raspberry Pi's OpenOCD fork. This example uses a Raspberry
Pi Debug Probe (CMSIS-DAP); connect its SWDIO, SWCLK and GND pins to the target,
and power the target board. See the
[Debug Probe guide](https://www.raspberrypi.com/documentation/microcontrollers/debug-probe.html)
for the wiring and probe setup.

On Linux, set `PROBE` to the HID device node for the Debug Probe (for example,
`/dev/hidraw0`). To identify the node, compare this host output before and
after connecting the probe, then inspect the candidate's vendor and product
IDs:

```sh
ls -l /dev/hidraw*
udevadm info --query=property --name=/dev/hidraw0
```

Match `ID_VENDOR_ID` and `ID_MODEL_ID` in the output to the Debug Probe. Install
the probe's host udev rules if needed, then start a named container with the
probe and project passed through:

```sh
IMAGE=pico-dev:local
PROBE=/dev/hidraw0

docker run --rm -it --init --name pico-debug \
  --device "$PROBE" \
  --group-add "$(stat -c '%g' "$PROBE")" \
  --mount "type=bind,source=$PWD,target=/workspaces/project" \
  --workdir /workspaces/project \
  "$IMAGE"
```

Build the smoke project for the same MCU as the connected board. Use the
matching OpenOCD target and ELF path from this table:

| Board | OpenOCD target | GDB ELF |
| --- | --- | --- |
| Pico (RP2040) | `target/rp2040.cfg` | `build/pico/pico_smoke.elf` |
| Pico 2 (RP2350) | `target/rp2350.cfg` | `build/pico2/pico_smoke.elf` |

In the container, start OpenOCD using the target config for your board. For
example, use `TARGET=rp2040` for Pico or `TARGET=rp2350` for Pico 2:

```sh
TARGET=rp2040
openocd -f interface/cmsis-dap.cfg -f "target/${TARGET}.cfg"
```

Leave OpenOCD running. From a second host terminal, start GDB in the same
container, using the ELF that matches the connected board. For Pico:

```sh
docker exec -it pico-debug \
  gdb-multiarch /workspaces/project/build/pico/pico_smoke.elf
```

For Pico 2, use the RP2350 build instead:

```sh
docker exec -it pico-debug \
  gdb-multiarch /workspaces/project/build/pico2/pico_smoke.elf
```

At the GDB prompt, connect, halt, program and run the target:

```text
target extended-remote localhost:3333
monitor reset halt
load
continue
```

For your own project, replace the ELF path with its build output. OpenOCD's
interface and target configs must match your probe and MCU; the server's GDB
port is 3333 by default. Exit the GDB session, stop OpenOCD with Ctrl+C, then
exit the container. See the
[OpenOCD User's Guide](https://openocd.org/doc/html/) for other probes and
target configurations.

## Validation

From the repository root, build the image and run the validation script:

```sh
docker buildx build --load \
  --file images/pico-dev/Dockerfile \
  --build-arg IMAGE_VERSION="dev-$(git rev-parse --short=12 HEAD)" \
  --tag pico-dev:local .
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  pico-dev:local bash /repo/scripts/validate-pico.sh
```

Validation builds C firmware for RP2040 and both RP2350 architectures, builds
Rust for Cortex-M0+, Cortex-M33 and RISC-V, runs Ceedling and runs pytest. It
also exercises Python analysis/coverage, local HTTP/YAML, serial loopback,
HID enumeration, editable packaging and actual headless Chromium rendering.
Native C checks exercise formatting, static analysis and coverage reports.
It does not flash a board, test USB access or collect target-board coverage.

## Versioning and references

This image shares the repository release version with all other images.
Container tags omit the repository tag's leading `v`. See the root
[README](../../README.md) for shared release policy,
[CONTRIBUTING](../../CONTRIBUTING.md) for maintenance guidance, and
[third-party notices](../../docs/THIRD-PARTY-NOTICES.md) for redistribution
details.

To update Arm GNU, picotool, OpenOCD or Python dependencies, see
[CONTRIBUTING.md: Common development tools](../../CONTRIBUTING.md#common-development-tools).
Checksum-verified tool archives are listed in
[tools-sha256.sum](tools-sha256.sum); verify new upstream releases against
official channels before updating `tools-sha256.sum` and the Dockerfile.

- [Pico SDK documentation](https://www.raspberrypi.com/documentation/microcontrollers/c_sdk.html)
- [picotool](https://github.com/raspberrypi/picotool)
