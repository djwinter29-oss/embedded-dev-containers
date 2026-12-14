# pico-dev

Development environment for Raspberry Pi Pico boards using RP2040 or RP2350.

## Start here

1. [Pull or build the image](#pull-or-build).
2. [Run it with your project](#interactive-development).
3. [Build a sample application](#build-firmware).
4. [Flash it to a board](#hardware-access).
5. [Validate the image](#validation).

**More:** [Environment](#environment) ·
[Hardware access](#hardware-access) ·
[Limitations](#limitations) ·
[Versioning and references](#versioning-and-references)

## Pull or build

### Pull a published image

After a stable release has been published, pull its versioned tag:

```sh
OWNER=djwinter29-oss
VERSION=1.0.0-sdk2.3.0-arm13.3.rel1
IMAGE="ghcr.io/$OWNER/pico-dev:$VERSION"
docker pull "$IMAGE"
```

Check the [GHCR package page](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/pico-dev)
for available tags. Forks publish under their own owner.

### Build locally

From the repository root, build for the host's architecture:

```sh
docker buildx build --load \
  --file images/pico-dev/Dockerfile \
  --build-arg IMAGE_VERSION="$(cat images/pico-dev/version)" \
  --tag pico-dev:local .
```

## Environment

### Versions and reproducibility

| Component | Selected version |
| --- | --- |
| OS | Ubuntu 26.04, multi-platform base digest pinned in the Dockerfile |
| Pico SDK | 2.3.0 with submodules at `/opt/pico-sdk` (`PICO_SDK_PATH`) |
| Arm GNU Toolchain | 13.3.Rel1, checksum-verified |
| picotool | 2.3.1 |
| OpenOCD | Raspberry Pi fork, 0.12.0+dev |
| Rust | 1.100.1 with RP2040 and RP2350 Cortex-M and RISC-V targets |
| Ceedling | 1.2.3 (Unity and CMock) |
| Python tools | pytest, pyserial, pytest-timeout and ruff; version- and hash-locked |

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

- Pico SDK and its submodules, CMake, Ninja, and the Arm GNU cross-compiler.
- `picotool` and Raspberry Pi's OpenOCD fork for RP2040/RP2350 workflows.
- Rust targets for Cortex-M0+, Cortex-M33 and Hazard3 RISC-V, plus clippy,
  rustfmt and llvm-tools.
- Ceedling and the hash-locked Python test tools.

## Limitations

The image does not include `probe-rs`, `elf2uf2-rs`, physical boards or
proprietary tools. Hardware flashing is not exercised by image validation.

## Interactive development

Set `IMAGE` to a published tag or the local image built above, then run from
your project directory:

```sh
IMAGE=ghcr.io/OWNER/pico-dev:VERSION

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

## Hardware access

For Linux Docker Engine, put the board in BOOTSEL mode and pass its USB device
node to Docker. If `lsusb` reports Bus 001 Device 004, use
`/dev/bus/usb/001/004` below. Install the Raspberry Pi udev rules on the host;
the example adds the device's group so the non-root container user can access
it. USB paths can change when the board resets. `/dev/bus/usb` itself is a
directory and cannot be passed with `--device`.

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

For serial access, also pass the board's device, for example
`--device /dev/ttyACM0`. Docker Desktop may need additional USB passthrough
tooling.

## Validation

From the repository root, build the image and run the validation script:

```sh
docker buildx build --load \
  --file images/pico-dev/Dockerfile \
  --build-arg IMAGE_VERSION="$(cat images/pico-dev/version)" \
  --tag pico-dev:local .
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  pico-dev:local bash /repo/scripts/validate-pico.sh
```

Validation builds C firmware for RP2040 and both RP2350 architectures, builds
Rust for Cortex-M0+, Cortex-M33 and RISC-V, runs Ceedling and runs pytest. It
does not flash a board or test USB access.

## Versioning and references

The configured image version is recorded in [version](version). See the root
[README](../../README.md) for shared release policy,
[CONTRIBUTING](../../CONTRIBUTING.md) for maintenance guidance, and
[third-party notices](../../docs/THIRD-PARTY-NOTICES.md) for redistribution
details.

- [Pico SDK documentation](https://www.raspberrypi.com/documentation/microcontrollers/c_sdk.html)
- [picotool](https://github.com/raspberrypi/picotool)
