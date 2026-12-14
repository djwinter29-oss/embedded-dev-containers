# embedded-dev-containers

Reusable Docker development environments for embedded systems, including Zephyr, C/C++, Rust, and embedded toolchains.

Versioned Linux development environments for local work, reproducible builds and
CI. Each image has its own Dockerfile, dependencies and release version. There is
no shared base image to couple otherwise independent toolchains.

## Images and status

| Image | Status | Purpose |
| --- | --- | --- |
| `ghcr.io/OWNER/zephyr-dev` | Implemented; published only after a maintainer release | Zephyr builds, Ztest, FFF and Twister |
| `ghcr.io/OWNER/pico-dev` | Implemented; release required | Raspberry Pi Pico (RP2040/RP2350): Pico SDK, Arm GNU, picotool, OpenOCD, Rust, Ceedling and pytest |
| `ghcr.io/OWNER/stm32-dev` | Implemented; release required | STM32: Arm GNU, OpenOCD, ST-LINK tools, gdb-multiarch, Rust, Ceedling and pytest |
| `ghcr.io/OWNER/esp-idf-dev` | Implemented; release required | ESP32 family: ESP-IDF, Xtensa/RISC-V toolchains, esptool, OpenOCD, Rust (espup), Ceedling and pytest |
| `ghcr.io/OWNER/embedded-c-dev` | Implemented (generic fallback); release required | Portable C/C++, Ceedling, Unity, CMock and GNU Arm tools |
| `ghcr.io/OWNER/embedded-rust-dev` | Implemented; release required | Embedded Rust, native tests and Cortex-M/RISC-V cross-compilation |
| `ghcr.io/OWNER/esp-idf` | Planned, not available | Espressif ESP-IDF development, builds and testing |

The implemented images use upstream Linux bases directly; there is no shared base
image or layered image hierarchy.

`OWNER` is the lowercase GitHub repository owner. Publishing derives it from
GitHub automatically, including in forks. **No images are published merely by
adding these files.** Until the first release, use the local build below.

## Zephyr environment

| Component | Selected version |
| --- | --- |
| OS | Ubuntu 24.04 LTS, multi-platform base digest pinned in the Dockerfile |
| Zephyr | 4.5.0, commit `41d10b59730406bbab4ca9f1fbbe9e96aafb4966` |
| Zephyr SDK | 1.0.1, checksum-verified upstream distributions |
| SDK GNU compiler | GCC 14.3.0 (Arm, RISC-V, x86 and Espressif Xtensa ESP32/S2/S3 toolchains) |
| esptool | 5.7.0 (hash-locked; used by `west flash` for ESP32 boards) |
| hal_espressif | Zephyr 4.5.0 manifest revision `cc81db00233af6020f2fea9fbb0d0098fb3d0d86` (no binary blobs) |
| west | 1.5.0 |
| CMake | 3.31.10 |
| Ninja | 1.13.2 |
| Python | Ubuntu's 3.12 series; security patch versions follow Ubuntu |

All Python application dependencies are version- and hash-locked in
[requirements.lock](images/zephyr-dev/requirements.lock). Host GCC, devicetree
compiler and other OS packages follow Ubuntu security updates. Their exact
installed versions are recorded in `/opt/os-packages.txt`; Python versions are
recorded in `/opt/python-packages.txt`. A clean rebuild is not promised to be
bit-for-bit identical: use a published image **digest** when exact reuse matters.

Native container platforms: **linux/amd64** and **linux/arm64**. CI is configured
to validate each on its own GitHub-hosted runner. Linux Docker Engine, Docker Desktop on macOS
(including Apple Silicon), and Docker Desktop/WSL2 on Windows can run the Linux
images. Examples below use a POSIX shell; on Windows, run them in WSL2.
Cross-running an AMD64 container on ARM64 is not the supported test path.

Included:

- SDK Arm, RISC-V, x86 and Espressif Xtensa cross-compilers, SDK QEMU and OpenOCD host tools.
- Git, host C/C++ compilers, Python virtual environment, CMake, Ninja,
  devicetree tools and Zephyr's base/build-test/run-test Python dependencies.
- A source workspace at `/opt/zephyrproject`, with Zephyr, CMSIS/CMSIS 6,
  Nordic and STM32 HALs pinned by Zephyr's manifest. The resolved upstream
  manifest (also listing optional, unfetched projects) is recorded in
  `/opt/zephyrproject/west-resolved.yml`.
- Ztest and FFF from Zephyr itself, driven by Twister; **no Ceedling**.
- Non-root `developer` user (UID/GID `1000:1000`), no sudo, working directory
  `/workspaces`. The Python environment is on `PATH` in both shells and CI.

Not included: every vendor HAL/module, every SDK architecture (for example other
Xtensa DSP cores), Espressif's Wi-Fi/Bluetooth binary blobs, proprietary probe
tools, physical boards or a USB/udev service. Some applications require additional
manifest modules or host utilities. The initially selected toolchains cover many
boards, not every board in Zephyr. See [extending the image](#additional-modules).

### ESP32 family

Included: Xtensa toolchains for ESP32, ESP32-S2 and ESP32-S3, the RISC-V toolchain
used by ESP32-C3/C6/H2, the `hal_espressif` module and `esptool`. Validated by
building Hello World for `esp32_devkitc/esp32/procpu`, `esp32s2_devkitc/esp32s2`,
`esp32s3_devkitc/esp32s3/procpu` and `esp32c3_devkitm`. Flashing and running on
hardware has not been validated. Wi-Fi and Bluetooth need Espressif's proprietary
binary blobs, which are not bundled; fetch them in your own workspace with
`west blobs fetch hal_espressif` after reviewing their licence.

```sh
west build -p always -b esp32s3_devkitc/esp32s3/procpu \
  "$ZEPHYR_BASE/samples/hello_world" -d build/hello-esp32s3
# Flash from Linux by passing the serial device into the container, for example:
#   docker run --rm -it --device /dev/ttyUSB0 ... zephyr-dev
west flash -d build/hello-esp32s3 --esp-device /dev/ttyUSB0
```

The container user must be allowed to open the device (for example `--group-add`
with the host's `dialout` GID). USB passthrough is not supported on Docker Desktop
for macOS/Windows without extra tooling.

## C/C++ and Rust environments

Independently built and versioned environments:

| Environment | Initial version | Guide |
| --- | --- | --- |
| `pico-dev` | `1.0.0-sdk2.3.0-arm13.3.rel1` | [Pico SDK, Rust, picotool, OpenOCD and pytest](images/pico-dev/README.md) |
| `stm32-dev` | `1.0.0-arm13.3.rel1-rust1.100.1` | [Arm GNU, ST-LINK, OpenOCD, Rust and pytest](images/stm32-dev/README.md) |
| `esp-idf-dev` | `1.0.0-idf5.5.6-rust1.100.1` | [ESP-IDF, Rust (Xtensa/RISC-V) and pytest](images/esp-idf-dev/README.md) |
| `embedded-c-dev` | `1.0.0-gcc13-ceedling1.2.3` | [C/C++ build, Ceedling and Unity/CMock usage](images/embedded-c-dev/README.md) |
| `embedded-rust-dev` | `1.0.0-rust1.100.1` | [Rust host tests and bare-metal targets](images/embedded-rust-dev/README.md) |

Both use non-root development users and support bind-mounted projects. C/C++
includes native GCC/G++, CMake, Ninja, cppcheck, GDB and a GNU Arm compiler.
Rust includes Cargo, Clippy, rustfmt, LLVM tools, and four installed Cortex-M
and RISC-V targets. Neither depends on the Zephyr image.

## Pull or build

Examples assume the Docker CLI can access its daemon. On Linux, use rootless
Docker or prefix Docker commands with your administrator-approved `sudo` setup
if needed. Docker-group membership grants effectively root-level host access;
it is not required by this repository.

After a release has been published:

```sh
# Set this to the lowercase owner of your GitHub repository.
OWNER=djwinter29-oss
VERSION=1.1.0-zephyr4.5.0-sdk1.0.1
IMAGE="ghcr.io/$OWNER/zephyr-dev:$VERSION"
docker pull "$IMAGE"
```

Public GHCR packages can be pulled anonymously after their visibility has been
set to public. `latest` exists only after an explicit promotion; prefer the
versioned tag (`dev` is for unreleased testing only), or `ghcr.io/OWNER/zephyr-dev@sha256:...` for locked CI builds.

Build from the repository root without GHCR access:

```sh
docker buildx build --load \
  --file images/zephyr-dev/Dockerfile \
  --build-arg IMAGE_VERSION="$(cat images/zephyr-dev/version)" \
  --build-arg SOURCE_URL="https://github.com/$(gh repo view --json nameWithOwner --jq .nameWithOwner)" \
  --build-arg VCS_REF="$(git rev-parse HEAD)" \
  --build-arg BUILD_DATE="$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  --tag zephyr-dev:local .
IMAGE=zephyr-dev:local
```

The `gh` command above is only for local source metadata; if unavailable, supply
your repository URL directly. Use `--no-cache --pull` for a security refresh.
Downloads and extraction require several GB of disk; allow at least 15 GB free
for an initial build and its cache.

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

This arbitrary-UID mode can read the bundled workspace and SDK, but cannot update
their files. Do not solve permissions by running ordinary builds as root or by
making host source directories world-writable.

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

`-p always` removes the selected build directory's previous build. Keep separate
build directories for different targets. Use `west boards` to list names; a board
may still need modules not bundled here. The default 32-bit `native_sim` is
supported on AMD64 through multilib; use `native_sim/native/64` on ARM64.

### Ztest, FFF and Twister

From the host, in this repository:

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

### Additional modules

As the default developer user, fetch an additional project from the pinned
manifest when needed (network required):

```sh
cd /opt/zephyrproject
west update --narrow -o=--depth=1 mbedtls
```

Changes to this workspace are container-local unless persisted. For repeatable
team use, add required modules to a derived image or maintain a bind-mounted west
workspace. For your own complete workspace at `/workspaces/project`, explicitly
set `ZEPHYR_BASE=/workspaces/project/zephyr` when running the container, then run
west inside that workspace. Keep it on Zephyr 4.5.0; other Zephyr releases need
their own validated Python/SDK dependency set.

### GitHub Actions consumers

After publishing, a downstream repository can use this in a job:

```yaml
jobs:
  build:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 # v6
        with:
          persist-credentials: false
      - name: Build with the development image
        env:
          IMAGE: ghcr.io/OWNER/zephyr-dev:1.1.0-zephyr4.5.0-sdk1.0.1
        run: |
          docker run --rm --init \
            --user "$(id -u):$(id -g)" \
            --env HOME=/tmp --env XDG_CACHE_HOME=/tmp \
            --mount "type=bind,source=$GITHUB_WORKSPACE,target=/workspaces/app" \
            --workdir /workspaces/app \
            "$IMAGE" west build -p always -b qemu_cortex_m3 . -d build
```

Replace `OWNER` (or use your organization's configured image reference). Pin the
image digest in production CI. Using `docker run` explicitly avoids the root-user
and filesystem assumptions of Actions job-level containers.

## Versioning and releases

Each image is independently versioned. The initial Zephyr tag is:

```text
1.1.0-zephyr4.5.0-sdk1.0.1
|     |           |
|     Zephyr      SDK version
environment SemVer
```

Each version lives in its image directory:
[Zephyr](images/zephyr-dev/version), [C/C++](images/embedded-c-dev/version),
[Rust](images/embedded-rust-dev/version).
Increment the environment version for every published change, including security
rebuilds. Major versions indicate breaking environment/workflow changes; minor
versions add compatible capabilities; patch versions fix or refresh an existing
environment. Changing Zephyr, its SDK, the C compiler major, Ceedling or Rust must
also change the corresponding descriptive suffix.
Do not move Git release tags or reuse a published version; publishing refuses to
overwrite an existing version tag.

### Published tags

| Event | Tags | Mutable |
|---|---|---|
| Release `zephyr-dev/v1.1.0-zephyr4.5.0-sdk1.0.1` | `1.1.0-zephyr4.5.0-sdk1.0.1` and `1.1.0` | No |
| Manual publish with **promote_latest** | `latest` | Yes, deliberately |
| Push to `main` changing an image | `dev-<12-char-sha>` and `dev` | `dev` moves |
| Pull request | nothing published | n/a |

Guidance: pin the full release tag or `@sha256:` digest in CI and production,
use `latest` or a release tag for daily work, and use `dev` only to try unreleased
`main` builds. `dev` images are never releases and never move `latest`. The `1.1.0`
alias is unique because the environment SemVer is never reused. Moving `1.0`/`1`
series aliases are intentionally not provided.

- Pull requests (including forks) and manual validation runs build and test
  **without publishing**. Pushes to `main` also validate and, through
  **Publish dev images**, publish `dev` tags for the changed images only.
- A weekly clean validation rebuild detects upstream/package breakage without
  moving published tags. It is not an automatic security release.
- A published stable GitHub Release tagged
  `zephyr-dev/v1.1.0-zephyr4.5.0-sdk1.0.1` builds, tests and publishes the version.
  The equivalent C and Rust release tags are
  `embedded-c-dev/v1.0.0-gcc13-ceedling1.2.3` and
  `embedded-rust-dev/v1.0.0-rust1.100.1`. Only the named image is published.
  Drafts, prereleases and unregistered image names do not publish automatically.
- Alternatively, manually run **Publish images** with an existing matching
  Git tag. The tag must point to a commit on the repository's default branch.
- Only a manual publish with **promote_latest** enabled moves `latest`. A normal
  commit or GitHub Release does **not** move it. For the first release, use the
  manual publish path with promotion enabled if you want `latest`.

Both native architectures must pass validation before the versioned
multi-platform manifest or `latest` is published. Intermediate
`VERSION-amd64`/`VERSION-arm64` tags are implementation artifacts, not consumer
release references; one may exist if the other architecture fails.
A publish for an already released version fails by design; make a new patch
release for any dependency refresh. To move `latest` to an existing release, run
`docker buildx imagetools create --tag ghcr.io/OWNER/IMAGE:latest ghcr.io/OWNER/IMAGE:VERSION`
with a token that has `write:packages`. Intermediate `dev-<sha>-<arch>` tags are
implementation artifacts; clean up old `dev-*` package versions periodically (keep
about the last 10) in the package settings or with a retention workflow.

Publishing uses `GITHUB_TOKEN` with `packages: write` only on publishing jobs.
Actions are commit-pinned, checkout credentials are not persisted, and no
`pull_request_target` workflow executes untrusted code.

Before publishing, create two GitHub environments: **ghcr-dev** (restricted to
the `main` branch, no reviewers, used by dev publishing) and **ghcr-release**.
For **ghcr-release** configure
required reviewers and tag deployment restrictions, and protect the default
branch and all three image-scoped release tag patterns. Environment approvals are only enforced when
configured in repository settings. Ensure Actions can write packages. After the
first push, set each GHCR package's visibility to **public**; a public repository
does not automatically make a newly created package public.

## Validation

Requires Docker Engine/Desktop and Buildx. From the repository root after a
local build of each image:

```sh
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  zephyr-dev:local bash /repo/scripts/validate-zephyr.sh

docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  embedded-c-dev:local bash /repo/scripts/validate-embedded-c.sh

docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  embedded-rust-dev:local bash /repo/scripts/validate-embedded-rust.sh

docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  pico-dev:local bash /repo/scripts/validate-pico.sh

docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  stm32-dev:local bash /repo/scripts/validate-stm32.sh

docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  esp-idf-dev:local bash /repo/scripts/validate-esp-idf.sh

# Optional persistent reports (directory must be writable by container UID 1000).
mkdir -p build/validation
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  --mount "type=bind,source=$PWD/build/validation,target=/results" \
  zephyr-dev:local bash /repo/scripts/validate-zephyr.sh /results
```

The Zephyr script verifies non-root operation, versions/toolchain availability, Python
dependency consistency, native Hello World execution, Arm, RISC-V and ESP32/S2/S3/C3 builds,
and two Ztest/FFF test cases actually executed on **both** native_sim and QEMU.
It rejects skipped-only Twister runs. `VALIDATION_JOBS` defaults to 2 for modest
hosts. CI runs the same script on both native architectures.
The [C/C++](images/embedded-c-dev/README.md) and
[Rust](images/embedded-rust-dev/README.md) guides describe their own executed
checks. CI selects only affected images for source changes; shared infrastructure
changes, scheduled rebuilds and manual validation select all three.

Static checks (install [Hadolint 2.16.1](https://github.com/hadolint/hadolint/releases/tag/v2.16.1)
and [actionlint 1.7.12](https://github.com/rhysd/actionlint/releases/tag/v1.7.12)):

```sh
hadolint images/*/Dockerfile
actionlint
for script in scripts/*.sh; do bash -n "$script"; done
python3 -m unittest discover -s tests -p test_ci_images.py -v
```

The build itself validates Dockerfile syntax; Hadolint adds Dockerfile best
practice checks. A successful static check alone is not proof of a working SDK.
See workflow runs for actual validation results; no remote CI success is implied
by the presence of the workflows.

## Maintenance, security and licences

See [CONTRIBUTING.md](CONTRIBUTING.md) for adding independently maintained images,
dependency updates and release preparation, and [SECURITY.md](SECURITY.md) for
security reporting and update expectations.

Repository-authored Dockerfiles, scripts and tests use the existing
[MIT licence](LICENSE). Containers also redistribute Ubuntu, Zephyr, the SDK and
Python dependencies under their respective licences; the OCI `licenses=MIT`
label describes repository-authored material, **not** every bundled component.
Retain upstream licence/copyright files, check redistribution obligations when
updating or adding tools, and provide corresponding source where required.
See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

### Official references

- [Zephyr 4.5.0 getting started](https://docs.zephyrproject.org/4.5.0/develop/getting_started/index.html)
- [SDK 1.0.1 installation and compatibility](https://docs.zephyrproject.org/4.5.0/develop/toolchains/zephyr_sdk.html)
- [Native simulator](https://docs.zephyrproject.org/4.5.0/boards/native/native_sim/doc/index.html)
- [Ztest](https://docs.zephyrproject.org/4.5.0/develop/test/ztest.html)
- [Twister](https://docs.zephyrproject.org/4.5.0/develop/twister/index.html)
- [GitHub: publishing Docker images](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images)
- [GHCR authentication and visibility](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
