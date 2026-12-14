# embedded-c-dev

Portable embedded C/C++ development and native unit testing, independent of
Zephyr. Published name: `ghcr.io/OWNER/embedded-c-dev`.
Image platforms: `linux/amd64` and `linux/arm64`, with native CI jobs for each.

## Environment

| Component | Version / policy |
| --- | --- |
| Ubuntu | 24.04 LTS, digest-pinned base |
| Ceedling | 1.2.3 |
| Unity / CMock | 2.7.2 / 2.7.2, bundled with Ceedling |
| Bundler | 2.6.9 |
| Ruby | Ubuntu's 3.2 series |
| Host GCC/G++ | 13 series, checked at build time |
| GNU Arm, CMake, Ninja, cppcheck, GDB | Ubuntu packages; security updates follow Ubuntu |

The validated ARM64 build has host GCC 15.2.0, GNU Arm GCC 14.2.1, Ruby 3.3.8,
CMake 4.2.3 and Ninja 1.13.2. OS security updates can change these package versions.

[Gemfile.lock](Gemfile.lock) freezes transitive Ruby versions and gem checksums.
Installed Ruby and OS inventories are in `/opt/ruby-packages.txt` and
`/opt/os-packages.txt`. Pin the published image digest for exact OS tool versions.
This image does not contain Zephyr, west, Rust or ESP-IDF.

The GNU Arm compiler supports freestanding compilation. Full board firmware
linking requires your project's startup code, linker script, board support and
any required C/C++ runtime libraries. Newlib/libstdc++ target libraries and vendor
SDKs are not bundled. Ceedling's included defaults run tests natively, not on
physical hardware.

## Build and run

From the repository root:

```sh
docker buildx build --load -f images/embedded-c-dev/Dockerfile \
  --build-arg IMAGE_VERSION="$(cat images/embedded-c-dev/version)" \
  -t embedded-c-dev:local .
```

Or, after the first release:

```sh
OWNER=djwinter29-oss
docker pull "ghcr.io/$OWNER/embedded-c-dev:1.0.0-gcc15-ceedling1.2.3"
```

From a project directory:

```sh
IMAGE=embedded-c-dev:local
docker run --rm -it --init \
  --mount "type=bind,source=$PWD,target=/workspaces/app" \
  --workdir /workspaces/app "$IMAGE"
```

Inside the container:

```sh
ceedling new example
cd example
# Add production code under src/ and Unity tests under test/.
ceedling test:all
ceedling version
```

For an existing CMake project, use `cmake -S . -B build -G Ninja`,
`cmake --build build`, then `ctest --test-dir build --output-on-failure`.
Ceedling includes Unity and CMock; including `mock_sensor.h` in a test requests
generation of a mock for `sensor.h`. See the repository's
[working example](../../tests/embedded-c-smoke/).

The default user is `developer`, UID/GID `1000:1000`, without sudo. For a different
Linux host UID, add `--user "$(id -u):$(id -g)" --env HOME=/tmp` to `docker run`.
The bundled gems are read-only and available to either UID; normal builds never
need root. See the [root README](../../README.md) for daemon permissions.

## Validation and release

From the repository root:

```sh
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  embedded-c-dev:local bash /repo/scripts/validate-embedded-c.sh
```

Validation checks the tools, executes two Unity tests using generated CMock
expectations, runs a C++17 executable, and compiles freestanding C for Cortex-M3.
It copies fixtures into a temporary writable directory rather than modifying the
source mount.

Release tag: `embedded-c-dev/v1.0.0-gcc15-ceedling1.2.3`. Use the shared **Publish
images** workflow; only manual promotion updates this package's `latest`.
See [contributing](../../CONTRIBUTING.md) and
[third-party notices](../../docs/THIRD-PARTY-NOTICES.md) before publishing.
