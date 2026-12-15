# embedded-c-dev

Portable embedded C/C++ development and native unit testing, independent of
Zephyr.

## Start here

1. [Pull or build the image](#pull-or-build).
2. [Run it with your project](#interactive-development).
3. [Cross-compile for Cortex-M](#cross-compiling-for-cortex-m).
4. [Create and run unit tests](#native-tests).
5. [Validate the image](#validation).

**More:** [Environment](#environment) ·
[Cortex-M cross-compilation](#cross-compiling-for-cortex-m) ·
[Limitations](#limitations) ·
[Versioning and references](#versioning-and-references)

## Pull or build

### Pull a published image

Pull the moving development image:

```sh
docker pull ghcr.io/djwinter29-oss/embedded-c-dev:dev
```

`dev` tracks unreleased builds and can move. For reproducible use, choose a
release tag or digest from the
[GHCR package page](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/embedded-c-dev).
Forks publish under their own owner.

### Build locally

From the repository root, build for the host's architecture:

```sh
docker buildx build --load \
  --file images/embedded-c-dev/Dockerfile \
  --build-arg IMAGE_VERSION="dev-$(git rev-parse --short=12 HEAD)" \
  --tag embedded-c-dev:local .
```

## Environment

### Versions and reproducibility

The [Dockerfile](Dockerfile) declares the base image, host compiler, Ceedling
and Bundler pins. Unity and CMock are bundled with Ceedling.
[Gemfile.lock](Gemfile.lock) freezes transitive Ruby versions and gem checksums.
Other build tools come from Ubuntu packages and can change with security updates.

Python test tools are version- and hash-locked in
[requirements.lock](requirements.lock), with direct pins in
[requirements.in](requirements.in). They run from `/opt/venv`, which is on `PATH`
in shells and CI. The installed Python inventory is `/opt/python-packages.txt`.

Installed gem and OS package inventories are in `/opt/ruby-packages.txt` and
`/opt/os-packages.txt`. Pin the published image digest when exact OS tool
versions matter.

The image supports **linux/amd64** and **linux/arm64**, with native CI jobs for
each architecture. It does not contain Zephyr, west, Rust or ESP-IDF.

### Included tools

| Component | Purpose |
| --- | --- |
| Host GCC/G++ | Native C/C++ compilation |
| GNU Arm cross-compiler | Freestanding C cross-compilation for Arm targets |
| CMake and Ninja | Build configuration and compilation |
| Ceedling, Unity and CMock | Native C unit testing and mock generation |
| cppcheck | C/C++ static analysis |
| `gdb-multiarch` | Debugging tools for supported architectures |
| pytest, pytest-timeout, pyserial and Ruff | Python test automation, serial communication and linting |

## Limitations

The GNU Arm compiler can compile freestanding code. Linking complete board
firmware requires your project's startup code, linker script, board support
and any required C/C++ runtime libraries. Newlib/libstdc++ target libraries
and vendor SDKs are not bundled. Ceedling's included defaults run tests on the
host, not on physical hardware.

## Interactive development

Set `IMAGE` to a published tag or the local image built above, then run from
your project directory:

```sh
IMAGE=ghcr.io/djwinter29-oss/embedded-c-dev:dev

docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/app" \
  --workdir /workspaces/app \
  "$IMAGE"
```

The project is mounted at `/workspaces/app`, so changes and test output stay on
the host. The default user is `developer` (UID/GID `1000:1000`), without sudo.
For a different Linux host UID, add
`--user "$(id -u):$(id -g)" --env HOME=/tmp` to `docker run`. Bundled gems are
read-only and available to either UID; normal builds do not need root.

## Cross-compiling for Cortex-M

From the repository root inside the container, compile the validation
fixture as a freestanding Cortex-M3 object:

```sh
arm-none-eabi-gcc -mcpu=cortex-m3 -mthumb -ffreestanding \
  -Wall -Wextra -Werror \
  -Itests/embedded-c-smoke/src \
  -c tests/embedded-c-smoke/src/control.c \
  -o /tmp/control-arm.o
```

This produces an object file, not a complete firmware image. For your own
project, replace the source, include paths and CPU flags as needed. The
[validation script](../../scripts/validate-embedded-c.sh) uses the same
compile-only approach; see the
[fixture source](../../tests/embedded-c-smoke/src/control.c).

## Native tests

Inside the container, create a small Ceedling project and run its tests:

```sh
ceedling new example
cd example
# Add production code under src/ and Unity tests under test/.
ceedling test:all
ceedling version
```

For an existing CMake project:

```sh
cmake -S . -B build -G Ninja
cmake --build build
ctest --test-dir build --output-on-failure
```

Ceedling includes Unity and CMock; including `mock_sensor.h` in a test requests
generation of a mock for `sensor.h`. See the repository's
[working example](../../tests/embedded-c-smoke/).

## Validation

From the repository root, build the image and run the validation script:

```sh
docker buildx build --load \
  --file images/embedded-c-dev/Dockerfile \
  --build-arg IMAGE_VERSION="dev-$(git rev-parse --short=12 HEAD)" \
  --tag embedded-c-dev:local .
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  embedded-c-dev:local bash /repo/scripts/validate-embedded-c.sh
```

Validation checks the tools, executes two Unity tests using generated CMock
expectations, runs a C++ smoke executable, and compiles freestanding C for Cortex-M3.
It also checks Python dependency consistency, runs Ruff and exercises a pyserial
loopback through pytest with timeout support; this does not test physical serial
hardware.
It copies fixtures into a temporary writable directory rather than modifying
the source mount.

## Versioning and references

This image shares the repository release version with all other images.
Container tags omit the repository tag's leading `v`. Only explicit promotion
updates `latest`. See the root
[README](../../README.md), [CONTRIBUTING](../../CONTRIBUTING.md) and
[third-party notices](../../docs/THIRD-PARTY-NOTICES.md) for shared guidance.
