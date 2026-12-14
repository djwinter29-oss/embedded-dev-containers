# embedded-dev-containers

Reusable, independently versioned Docker development environments for embedded
systems. Each image has its own Dockerfile, dependencies and release version;
there is no shared base image coupling otherwise independent toolchains.

## Images

| Image | Version | Purpose | Package | Guide |
| --- | --- | --- | --- | --- |
| `ghcr.io/OWNER/zephyr-dev` | `1.1.0-zephyr4.5.0-sdk1.0.1` | Zephyr builds, Ztest, FFF and Twister | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/zephyr-dev) | [Zephyr SDK and usage](images/zephyr-dev/README.md) |
| `ghcr.io/OWNER/pico-dev` | `1.0.0-sdk2.3.0-arm13.3.rel1` | Raspberry Pi Pico SDK, Arm GNU, Rust, picotool, OpenOCD and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/pico-dev) | [Pico SDK, Rust and tools](images/pico-dev/README.md) |
| `ghcr.io/OWNER/stm32-dev` | `1.0.0-arm13.3.rel1-rust1.100.1` | STM32 Arm GNU, ST-LINK, OpenOCD, Rust and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/stm32-dev) | [Arm GNU, ST-LINK and Rust](images/stm32-dev/README.md) |
| `ghcr.io/OWNER/esp-idf-dev` | `1.0.0-idf5.5.6-rust1.100.1` | ESP32 ESP-IDF, Xtensa/RISC-V toolchains, Rust and pytest | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/esp-idf-dev) | [ESP-IDF and Rust](images/esp-idf-dev/README.md) |
| `ghcr.io/OWNER/embedded-c-dev` | `1.0.0-gcc15-ceedling1.2.3` | Portable C/C++, Ceedling, Unity, CMock and GNU Arm tools | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/embedded-c-dev) | [C/C++ build and tests](images/embedded-c-dev/README.md) |
| `ghcr.io/OWNER/embedded-rust-dev` | `1.0.0-rust1.100.1` | Embedded Rust, native tests and Cortex-M/RISC-V cross-compilation | [GHCR](https://github.com/djwinter29-oss/embedded-dev-containers/pkgs/container/embedded-rust-dev) | [Rust host tests and targets](images/embedded-rust-dev/README.md) |

These images are implemented and independently releasable; publication is
maintainer-controlled. Adding or changing files does not publish an image. The
GHCR links above open this repository's package pages. Set `OWNER` to the
lowercase GitHub repository owner when pulling a published image; forks publish
under their own owner and have different package pages.

Each image guide is the source of truth for its environment, build and run
examples, and image-specific validation. The images target `linux/amd64` and
`linux/arm64`; CI validates each on its native architecture. Linux Docker Engine,
Docker Desktop on macOS (including Apple Silicon), and Docker Desktop/WSL2 on
Windows can run the Linux images. Examples use a POSIX shell; on Windows, use
WSL2.

## Versioning and releases

Each image is independently versioned in `images/<image>/version`. Increment
the environment version for every published change, including security rebuilds.
Major versions indicate breaking environment/workflow changes; minor versions
add compatible capabilities; patch versions fix or refresh an existing
environment. Changes to significant toolchain versions must also update the
image's descriptive version suffix. Never move a Git release tag or reuse a
published version.

| Event | Tags | Behavior |
| --- | --- | --- |
| Stable release for `<image>/v<VERSION>` | `<VERSION>` and its `MAJOR.MINOR.PATCH` alias | Immutable; only the named image is published |
| Manual publish with `promote_latest` | `latest` | Moves only when explicitly promoted |
| Push to `main` changing an image | `dev-<12-char-sha>` and `dev` | Publishes changed images; `dev` moves |
| Pull request | None | Builds and tests without publishing |

Pin a full release tag or image digest (`@sha256:...`) in production CI. Use
`dev` only to try unreleased builds. Both native architectures must pass
validation before a release manifest or `latest` is published. Intermediate
architecture tags are implementation artifacts, not consumer references.

- A weekly clean validation rebuild checks upstream/package compatibility; it
  does not publish or automatically release security updates.
- A stable GitHub Release for a matching image-scoped tag, or a manual
  **Publish images** run for that existing tag, can publish the image. The tag
  must point to a commit on the default branch. Drafts, prereleases and
  unregistered image names do not publish automatically.
- Only a manual publish with `promote_latest` enabled moves `latest`. For the
  first release, use the manual publish path if `latest` should be created.
- A release cannot overwrite a published version. To move `latest` to an
  existing release, run
  `docker buildx imagetools create --tag ghcr.io/OWNER/IMAGE:latest ghcr.io/OWNER/IMAGE:VERSION`
  with a token that has `write:packages`. Periodically clean up old
  `dev-<sha>-<arch>` package versions (for example, retain the most recent 10).
- Publishing uses `GITHUB_TOKEN` with package-write permission only on publish
  jobs. Actions are commit-pinned, checkout credentials are not persisted, and
  no `pull_request_target` workflow executes untrusted code.
- Before publishing, configure the `ghcr-dev` environment for the default
  branch (without reviewers) and the protected `ghcr-release` environment with
  required reviewers and image-scoped tag restrictions. Protect the default
  branch and release tag patterns too; environment approvals apply only when
  configured in repository settings. Ensure Actions can write packages. After
  the first push, set each GHCR package's visibility to public if anonymous
  pulls are desired; a public repository does not make new packages public
  automatically.

See [contributing](CONTRIBUTING.md) for release preparation and image
maintenance.

## Validation and maintenance

Run the image-specific validation command in its guide. CI runs validation on
both native architectures; a README example alone does not imply a remote CI
success.

Static checks (install [Hadolint 2.16.1](https://github.com/hadolint/hadolint/releases/tag/v2.16.1)
and [actionlint 1.7.12](https://github.com/rhysd/actionlint/releases/tag/v1.7.12)):

```sh
hadolint images/*/Dockerfile
actionlint
for script in scripts/*.sh; do bash -n "$script"; done
python3 -m unittest discover -s tests -p test_ci_images.py -v
```

The build validates Dockerfile syntax; Hadolint adds Dockerfile best-practice
checks. Static checks alone do not prove an SDK works.

See [CONTRIBUTING.md](CONTRIBUTING.md) for adding images, dependency updates and
release preparation, and [SECURITY.md](SECURITY.md) for security reporting and
update expectations.

Repository-authored Dockerfiles, scripts and tests use the existing
[MIT licence](LICENSE). Containers also redistribute Linux distributions,
toolchains and dependencies under their respective licences; the OCI
`licenses=MIT` label describes repository-authored material, not every bundled
component. Retain upstream licence/copyright files, check redistribution
obligations when updating or adding tools, and provide corresponding source
where required. See [third-party notices](docs/THIRD-PARTY-NOTICES.md).

## Official references

- [GitHub: publishing Docker images](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images)
- [GHCR authentication and visibility](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
