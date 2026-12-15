# GitHub Copilot instructions

## Repository structure

- Each `images/<image>/` directory is an independent development environment.
  Keep images independently buildable, but release all images together from one
  `vMAJOR.MINOR.PATCH` repository tag. Do not introduce a shared base image just
  to deduplicate a short package list.
- Treat `CONTRIBUTING.md` as the source of truth for repository layout,
  dependency updates, CI, and release procedures.
- Docker builds use the repository root as context. The root `.dockerignore` is
  an allowlist; add required files there when introducing new build inputs.

## Making changes

- Before changing an image, inspect its Dockerfile, README,
  validator, fixtures, and relevant CI path selection.
- Keep each image's Dockerfile, README, dependency locks or
  checksums, validation assertions, and tests consistent when tool versions or
  capabilities change.
- Update directly related documentation when behavior, prerequisites, or
  supported tools change. Match examples to commands and versions that the
  image actually provides.
- Keep READMEs free of concrete tool/release versions and fixed image counts.
  Link to Dockerfiles, lock files and workflow pins; use release placeholders
  and unversioned upstream documentation links instead of duplicating pins.
- Preserve the non-root `developer` user, multi-platform support
  (`linux/amd64` and `linux/arm64`), and each image's independent dependencies.
- Prefer pinned releases, source commits, and verified checksums for standalone
  downloads. Do not add floating SDK/tool downloads or credentials to files.
  Pass build-only credentials through BuildKit secrets.
- Preserve volatile OCI revision and timestamp metadata after installation
  layers so release metadata does not invalidate toolchain caches.

## Validation

- Run the smallest relevant checks first. For image or toolchain changes, run
  the image's validator and account for both native CI architectures.
- For documentation-only changes, check links, anchors, shell examples, and
  `git diff --check`; do not run expensive image builds unless necessary.
- Do not claim that compile-only smoke tests produce bootable firmware, or that
  image validation tests physical hardware, USB access, or flashing unless a
  test actually does so.
- Do not create release tags or publish images unless the
  requested change calls for it. Follow `CONTRIBUTING.md` for release work.
