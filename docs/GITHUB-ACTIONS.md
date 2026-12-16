# GitHub Actions and workflows

This guide describes the repository's automation. See
[CONTRIBUTING](../CONTRIBUTING.md#releases) for release and maintenance procedures.

## Workflow overview

| Workflow | Trigger | Purpose |
| --- | --- | --- |
| [Validate images](../.github/workflows/validate.yml) | Pull requests, pushes to `main`, manual dispatch, weekly schedule | Run static checks and build/test affected images. Does not publish packages. |
| [Publish dev images](../.github/workflows/publish-dev.yml) | Changes to image inputs on `main`, or manual dispatch on `main` | Build and validate development images, then publish immutable commit tags and the moving `dev` tag. |
| [Publish images](../.github/workflows/publish.yml) | Push `vMAJOR.MINOR.PATCH`, or manual dispatch with an existing root release tag | Build/test all images on both platforms, stage candidates, then approve one shared-version release. |

The workflows use the shared
[build-image composite action](../.github/actions/build-image/action.yml).
[scripts/ci-images.py](../scripts/ci-images.py) owns the image registry,
path selection, tag parsing, OCI metadata and release digest verification.

## Validate images

Relevant pull requests and pushes to `main` run Hadolint, actionlint, shell
syntax checks, and the image-selector/release tests. A path selector chooses
affected images for native AMD64 and ARM64 build/validation jobs. Changes to
shared build or release infrastructure select all images.
Shared Python tooling helpers/fixtures also select all images; shared C tooling
helpers/fixtures select only C-capable images.

Weekly scheduled builds bypass BuildKit's cache to check clean rebuilds.
Validation never logs in to GHCR or publishes images. Markdown-only changes
are excluded from image selection; root README/documentation-only changes
are outside the workflow's path filters.
Image builds start only when selection finds images and static checks pass.

```mermaid
flowchart TD
    trigger["Pull request, main push, manual dispatch, or schedule"]
    trigger --> select["Select affected images"]
    trigger --> lint["Run static checks"]
    select --> changes{"Any images selected?"}
    changes -- Yes --> builds["Build and validate on native AMD64 and ARM64"]
    lint -- Pass --> builds
    changes -- No --> skip["Skip image builds"]
```

## Publish dev images

Changes to image inputs on `main` build affected images on both native
architectures. Manual dispatch is restricted to `main` and selects all images.
Publishing uses the `ghcr-dev` environment and package-write permission.

Each native build is pushed as an OCI candidate under a run-specific
`candidate-dev-<run-id>-<attempt>-<arch>` tag, then pulled and validated by
digest. Candidates can be visible before validation and are not consumer tags.
After both validations succeed, the final job creates
`dev-<12-character-commit>-amd64` and `dev-<12-character-commit>-arm64` tags
from the recorded digests and creates the multi-platform
`dev-<12-character-commit>` tag and moves `dev`. Development OCI version labels
use `dev-<12-character-commit>`. This workflow never moves `latest`.

```mermaid
flowchart TD
    trigger["Main push or manual dispatch on main"] --> select["Select images"]
    select --> changes{"Any images selected?"}
    changes -- No --> skip["Skip publishing"]
    changes -- Yes --> build["Build and push OCI candidates for both architectures"]
    build --> validate["Pull by digest and validate each candidate"]
    validate -- Failure --> stop["Do not publish dev tags"]
    validate -- Pass --> records["Record validated digests"]
    records --> gate{"All platform jobs passed?"}
    gate -- No --> stop
    gate -- Yes --> publish["Publish architecture tags and multi-platform dev tags"]
    publish --> verify["Verify index digests and documentation"]
```

## Publish images

### Start a release

After merging reviewed changes, push an unused annotated tag on `main`:

```sh
git fetch origin main
git tag -a v1.2.3 origin/main -m "Release 1.2.3"
git push origin v1.2.3
```

`1.2.3` is an example, not a claim that the release exists. Choose a version
unused across all packages, including legacy aliases. No image version files
need updating. A tag push starts the workflow. GitHub Release publication no
longer triggers builds.

### Build, stage, approve, publish

1. **Prepare:** validate the stable `vMAJOR.MINOR.PATCH` format and require the
   tagged commit to be on the default branch. Generate the complete matrix of
   registered images on both architectures. No changed-path filtering applies to releases.
2. **Stage and validate:** native platform jobs rebuild without BuildKit layer
   caching and push OCI images to `candidate-<run-id>-<attempt>-<arch>` in
   GHCR. Each job pulls its candidate by digest and runs its image validator.
   Candidates may be visible before validation and before approval; no stable
   tags are created at this stage.
3. **Record:** each staging job uploads a small JSON artifact with its image,
   architecture, version, source commit and registry digest, retained for 30 days.
4. **Approve:** after all staging jobs pass, approve the single
   `publish-release` deployment in `ghcr-release` using **Review deployments**.
   The environment must have required reviewers configured to enforce approval.
5. **Publish:** verify all digest records and preflight every image's version tag.
   Existing tags must contain the exact same platform digests (for failed-job
   retries), otherwise publishing fails. Create each multi-platform `1.2.3`
   tag from its recorded digests and verify both platforms.
6. **Record the release:** retain notes and digest metadata in a `release-summary`
   artifact for 30 days, then create one GitHub Release for `v1.2.3`, with source
   revision and image digests in its notes and attached `release-manifest.json`.
   If a published release already exists, preserve its title and notes, attach
   the manifest and, if its notes differ, attach generated `release-notes.md`.
   Existing assets must match the generated files; conflicting assets and
   draft or prerelease releases fail rather than being overwritten.

Every image uses the same version and source commit. Toolchain pins remain
image-specific. Pinned dependencies improve repeatability, but OS updates can
change rebuilds; pull by digest for an identical artifact.

```mermaid
flowchart TD
    trigger["Release tag push or manual dispatch"] --> prepare["Check tag and default-branch ancestry"]
    prepare --> build["Build and push OCI candidates for all images and architectures"]
    build --> validate["Pull by digest and validate each candidate"]
    validate -- Failure --> stop["Do not publish release tags"]
    validate -- Pass --> records["Record validated digests"]
    records --> gate{"All platform jobs passed?"}
    gate -- No --> stop
    gate -- Yes --> approval["ghcr-release protection checks and approval if configured"]
    approval --> preflight["Check all release tags for conflicts"]
    preflight --> publish["Publish and verify versioned indexes"]
    publish --> latest{"Promote latest?"}
    latest -- "Yes, on manual dispatch" --> promote["Promote verified indexes"]
    latest -- No --> summary["Retain release summary"]
    promote --> summary
    summary --> release["Create GitHub Release"]
```

### Recovery, promotion and protection

- Releases share one concurrency group. Wait for the current release to finish
  before starting another: GitHub retains only one running and one pending run
  and replaces older pending runs.
- GHCR publication is not atomic across packages. Re-run failed jobs only
  to reuse candidate digest records. Do not overwrite conflicting version tags;
  use a new version if rebuilding produces different digests.
- If only GitHub Release creation failed, download `release-summary` and finish
  the notes/assets manually rather than rebuilding the release. Rerunning an
  old tag uses its original workflow, not fixes merged afterwards.
- To recover a missing automatic run, use **Actions > Publish images > Run
  workflow**, select `main`, and enter the existing root tag. This rebuilds all
  images; avoid dispatching a tag whose run is already active or successful.
- Manual dispatch can optionally promote every image's `latest` tag after every
  versioned manifest is verified. Tag-push releases leave `latest` unchanged.
- Only the final job receives contents-write permission to create a GitHub
  Release. Staging and final publishing jobs receive package-write permission;
  validation/prepare jobs do not.
- Configure `ghcr-release` to allow `v*` tags and `main` dispatches. Protect the
  default branch and release tags. Set GHCR package visibility explicitly.
- Candidate manifests back released platform digests. Do not delete successful
  staging package versions while a release references them; only clean up
  abandoned, unreferenced candidates.

Existing image-scoped releases remain usable but do not trigger this workflow.
See [migration guidance](../CONTRIBUTING.md#migration-from-image-scoped-releases)
before the first unified release.

## Shared build action

The composite action accepts an image name and native architecture; `no-cache`
requests a clean build and optional `release-tag` selects the shared OCI version.
It checks the runner architecture, derives metadata, builds from the repository
root, and runs the validator with the repository mounted read-only. With a
`candidate-tag`, it pushes an OCI candidate, pulls it by digest, and records
the digest and annotations only after validation succeeds. Publication jobs must
authenticate to GHCR first.

Without a candidate tag, the action loads the image locally and does not publish.
Both modes produce `<image>:validation` and expose its version and lowercase GHCR
image name. Build-only credentials use BuildKit secrets.
Source revision and timestamp labels remain after tool installation layers.

## Per-image documentation in GHCR

GHCR does not provide a supported per-package README override for images in a
monorepo; its rendered README may still come from the linked repository root.
Each image instead includes its own README URL in the plain-text
`org.opencontainers.image.description` and in OCI
`org.opencontainers.image.documentation` metadata. Dev and release publishing
copy these fields into multi-platform index annotations, which GHCR uses for
the package description. Descriptions are validated against GHCR's
512-character limit.

CI pins these URLs to the image's source commit, so the guide matches the
published version. Local builds default `DOCUMENTATION_REF` to `main`; pass a
commit SHA as that build argument to pin local documentation too. The
`org.opencontainers.image.source` label remains the repository URL to preserve
package association and access permissions. Existing published versions are
not rewritten; the metadata takes effect on subsequent publications.

See [GitHub's container metadata documentation](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry#labelling-container-images).

## Image selection and workflow changes

The selector ignores Markdown paths and maps shared inputs to all images.
Run actionlint and
`python3 -m unittest discover -s tests -p test_ci_images.py -v`
after workflow changes. Keep `IMAGES`, path filters, fixtures and documentation
consistent when adding an image; follow [CONTRIBUTING](../CONTRIBUTING.md).
