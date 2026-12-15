# GitHub Actions and workflows

This guide describes the repository's automation. See
[CONTRIBUTING](../CONTRIBUTING.md) for release and maintenance procedures.

## Workflow overview

| Workflow | Trigger | Purpose |
| --- | --- | --- |
| [Validate images](../.github/workflows/validate.yml) | Pull requests, pushes to `main`, manual dispatch, weekly schedule | Run static checks and build/test affected images. Does not publish packages. |
| [Publish dev images](../.github/workflows/publish-dev.yml) | Changes to image inputs on `main`, or manual dispatch on `main` | Build and validate development images, then publish immutable commit tags and the moving `dev` tag. |
| [Publish images](../.github/workflows/publish.yml) | Published GitHub Releases, or manual dispatch with a release tag | Verify a release, build and validate both platforms, then publish version tags and optionally `latest`. |

The workflows use the shared
[build-image composite action](../.github/actions/build-image/action.yml).
Image selection and release metadata are handled by
[`scripts/ci-images.py`](../scripts/ci-images.py).

## Validate images

The workflow runs on relevant pull requests and pushes to `main`; its path
filters cover image inputs, tests, scripts, the shared action, the three
workflows, and `.dockerignore`. It also supports manual dispatch and runs a
weekly scheduled validation.

The lint job runs Hadolint, actionlint, shell syntax checks, and tests for the
image selector. The image job runs only when the selector finds affected
images. It uses native AMD64 and ARM64 runners, and scheduled builds bypass
BuildKit's layer cache to check clean rebuilds. Validation never logs in to
GHCR or publishes images.

Markdown-only changes are excluded from image selection, so README edits do
not trigger expensive builds. Root README and documentation-only changes are
not in the workflow's path filters.

## Publish dev images

Changes to image inputs on `main` select affected images and build each on
native AMD64 and ARM64 runners. Manual dispatch is restricted to `main` and
selects all registered images. The publishing jobs use the `ghcr-dev`
environment and package-write permission.

After both architectures pass validation, the workflow publishes
`dev-<12-character-commit>-amd64` and `dev-<12-character-commit>-arm64`
platform tags, then assembles the multi-platform `dev-<12-character-commit>`
tag and moves the `dev` tag to it. This workflow never moves `latest`.

## Publish images

A published, non-draft, non-prerelease GitHub Release can publish only a
registered image-scoped tag such as `pico-dev/v1.0.0-sdk2.3.0-arm13.3.rel1`.
Manual dispatch accepts the same tag format and can optionally promote the
release to `latest`.

Before building, the workflow verifies that the tag matches the image's
`version` file and points to a commit on the default branch. Release events
with no image-input changes since that image's previous release are skipped;
manual dispatch bypasses this no-change check. Release builds bypass the
BuildKit cache and use the `ghcr-release` environment.

Publishing concurrency is scoped to the image: different images can release
in parallel and receive separate deployment approvals. Runs for the same image
share a concurrency group, including across release versions. GitHub allows one
running and one pending run per group; a newer pending run replaces an older
pending run. Avoid queueing multiple releases of the same image.
For manual dispatch, select `main` to use the current workflow; the release tag
input still determines the image source commit.

The workflow publishes architecture-specific images only after each native
build and validator pass. Once both are available, it creates the immutable
version and SemVer alias tags. It moves `latest` only when `promote_latest` is
selected during manual dispatch. Release and dev publication workflows scope
package-write permission to their publishing jobs.

For environment protection, tag requirements, and step-by-step release
instructions, see [CONTRIBUTING: Releases](../CONTRIBUTING.md#releases).

## Shared build action

The local composite action builds and validates one image on a native runner.
Its required inputs are the registered image name and architecture
(`amd64` or `arm64`); `no-cache` optionally bypasses cached layers. It checks
that the runner architecture matches the requested architecture, reads image
metadata, builds with the repository root as context, and runs that image's
validator with the repository mounted read-only.

The action produces a local `<image>:validation` image and exposes its version
and lowercase GHCR image name as outputs. It does not authenticate to GHCR or
publish tags; the calling workflow handles publication after validation.
Build-only credentials are passed as BuildKit secrets.

## Image selection and workflow changes

`scripts/ci-images.py` maps image-specific files to their image and shared
inputs to all images. The selector ignores Markdown paths for build selection;
its tests are in `tests/test_ci_images.py`. Keep this mapping and the workflow
path filters aligned when adding or reorganizing image inputs. When changing a
workflow or composite action, run actionlint and the selector tests. Follow
[CONTRIBUTING](../CONTRIBUTING.md) when adding images or changing release
behavior.
