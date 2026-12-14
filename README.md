# embedded-dev-containers

Reusable Docker development environments for embedded systems, including Zephyr, C/C++, Rust, and embedded toolchains.

Versioned Linux development environments for local work, reproducible builds and
CI. Each image has its own Dockerfile, dependencies and release version. There is
no shared base image to couple otherwise independent toolchains.

## Images and status

| Image | Status | Purpose |
| --- | --- | --- |
| `ghcr.io/OWNER/embedded-base` | Optional, planned; not available | Shared development utilities, only if multiple images justify a common base |
| `ghcr.io/OWNER/embedded-c` | Planned, not available | Portable C/C++, Ceedling, Unity and CMock |
| `ghcr.io/OWNER/zephyr-dev` | Implemented; published only after a maintainer release | Zephyr builds, Ztest, FFF and Twister |
| `ghcr.io/OWNER/rust-embedded` | Planned, not available | Embedded Rust development and testing |
| `ghcr.io/OWNER/esp-idf` | Planned, not available | Espressif ESP-IDF development, builds and testing |

`zephyr-dev` currently builds directly on Ubuntu. The optional `embedded-base`
is not an existing dependency or a commitment to a layered image hierarchy.
Introduce it only after multiple implemented images demonstrate enough shared
maintenance to justify coupled base-image releases.

`OWNER` is the lowercase GitHub repository owner. Publishing derives it from
GitHub automatically, including in forks. **No images are published merely by
adding these files.** Until the first release, use the local build below.

## Zephyr environment

| Component | Selected version |
| --- | --- |
| OS | Ubuntu 24.04 LTS, multi-platform base digest pinned in the Dockerfile |
| Zephyr | 4.5.0, commit `41d10b59730406bbab4ca9f1fbbe9e96aafb4966` |
| Zephyr SDK | 1.0.1, checksum-verified upstream distributions |
| SDK GNU compiler | GCC 14.3.0 (Arm, RISC-V and x86 toolchains) |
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

- SDK Arm, RISC-V and x86 cross-compilers, SDK QEMU and OpenOCD host tools.
- Git, host C/C++ compilers, Python virtual environment, CMake, Ninja,
  devicetree tools and Zephyr's base/build-test/run-test Python dependencies.
- A source workspace at `/opt/zephyrproject`, with Zephyr, CMSIS/CMSIS 6,
  Nordic and STM32 HALs pinned by Zephyr's manifest. The resolved upstream
  manifest (also listing optional, unfetched projects) is recorded in
  `/opt/zephyrproject/west-resolved.yml`.
- Ztest and FFF from Zephyr itself, driven by Twister; **no Ceedling**.
- Non-root `developer` user (UID/GID `1000:1000`), no sudo, working directory
  `/workspaces`. The Python environment is on `PATH` in both shells and CI.

Not included: every vendor HAL/module, every SDK architecture, proprietary probe
tools, physical boards or a USB/udev service. Some applications require additional
manifest modules or host utilities. The initially selected toolchains cover many
boards, not every board in Zephyr. See [extending the image](#additional-modules).

## Pull or build

Examples assume the Docker CLI can access its daemon. On Linux, use rootless
Docker or prefix Docker commands with your administrator-approved `sudo` setup
if needed. Docker-group membership grants effectively root-level host access;
it is not required by this repository.

After a release has been published:

```sh
# Set this to the lowercase owner of your GitHub repository.
OWNER=djwinter29-oss
VERSION=1.0.0-zephyr4.5.0-sdk1.0.1
IMAGE="ghcr.io/$OWNER/zephyr-dev:$VERSION"
docker pull "$IMAGE"
```

Public GHCR packages can be pulled anonymously after their visibility has been
set to public. `latest` exists only after an explicit promotion; prefer the
versioned tag, or `ghcr.io/OWNER/zephyr-dev@sha256:...` for locked CI builds.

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
          IMAGE: ghcr.io/OWNER/zephyr-dev:1.0.0-zephyr4.5.0-sdk1.0.1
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
1.0.0-zephyr4.5.0-sdk1.0.1
|     |           |
|     Zephyr      SDK version
environment SemVer
```

The version lives in [images/zephyr-dev/version](images/zephyr-dev/version).
Increment the environment version for every published change, including security
rebuilds. Major versions indicate breaking environment/workflow changes; minor
versions add compatible capabilities; patch versions fix or refresh an existing
environment. Changing Zephyr or the SDK must also change the descriptive suffix.
Do not move Git release tags or intentionally reuse a published version.

- Pull requests (including forks), relevant pushes to `main`, and manual
  validation runs build and test **without publishing**.
- A weekly clean validation rebuild detects upstream/package breakage without
  moving published tags. It is not an automatic security release.
- A published stable GitHub Release tagged
  `zephyr-dev/v1.0.0-zephyr4.5.0-sdk1.0.1` builds, tests and publishes the version.
  Drafts, prereleases and other image tags do not publish this image.
- Alternatively, manually run **Publish zephyr-dev** with an existing matching
  Git tag. The tag must point to a commit on the repository's default branch.
- Only a manual publish with **promote_latest** enabled moves `latest`. A normal
  commit or GitHub Release does **not** move it. For the first release, use the
  manual publish path with promotion enabled if you want `latest`.

Both native architectures must pass validation before the versioned
multi-platform manifest or `latest` is published. Intermediate
`VERSION-amd64`/`VERSION-arm64` tags are implementation artifacts, not consumer
release references; one may exist if the other architecture fails.
Rerunning a publish rebuilds the images, so prefer a new patch release for any
dependency refresh rather than rerunning an already published version.

Publishing uses `GITHUB_TOKEN` with `packages: write` only on publishing jobs.
Actions are commit-pinned, checkout credentials are not persisted, and no
`pull_request_target` workflow executes untrusted code.

Before releasing, create the **ghcr-release** GitHub environment, configure
required reviewers and tag deployment restrictions, and protect the default
branch and `zephyr-dev/v*` tags. Environment approvals are only enforced when
configured in repository settings. Ensure Actions can write packages. After the
first push, set the GHCR package visibility to **public**; a public repository
does not automatically make a newly created package public.

## Validation

Requires Docker Engine/Desktop and Buildx. From the repository root after a
local build:

```sh
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  zephyr-dev:local bash /repo/scripts/validate-zephyr.sh

# Optional persistent reports (directory must be writable by container UID 1000).
mkdir -p build/validation
docker run --rm --init \
  --mount "type=bind,source=$PWD,target=/repo,readonly" \
  --mount "type=bind,source=$PWD/build/validation,target=/results" \
  zephyr-dev:local bash /repo/scripts/validate-zephyr.sh /results
```

The script verifies non-root operation, versions/toolchain availability, Python
dependency consistency, native Hello World execution, Arm and RISC-V builds,
and two Ztest/FFF test cases actually executed on **both** native_sim and QEMU.
It rejects skipped-only Twister runs. `VALIDATION_JOBS` defaults to 2 for modest
hosts. CI runs the same script on both native architectures.

Static checks (install [Hadolint 2.16.1](https://github.com/hadolint/hadolint/releases/tag/v2.16.1)
and [actionlint 1.7.12](https://github.com/rhysd/actionlint/releases/tag/v1.7.12)):

```sh
hadolint images/zephyr-dev/Dockerfile
actionlint
bash -n scripts/validate-zephyr.sh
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
