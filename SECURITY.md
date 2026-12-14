# Security

## Scope and reporting

Please report suspected vulnerabilities affecting repository code, CI and
release workflows, dependency definitions, or images published by this project.

These are development images, not minimal production application runtimes.
Do not mount the Docker socket, host credentials or sensitive directories into
untrusted builds. Avoid `--privileged`; physical probe access needs explicitly
scoped devices, host udev rules and a separate hardware validation strategy.

When enabled, report vulnerabilities privately using
[GitHub's Report a vulnerability feature](https://github.com/djwinter29-oss/embedded-dev-containers/security/advisories/new).
If private reporting is not enabled, contact the maintainer through the
[repository owner's GitHub profile](https://github.com/djwinter29-oss) to
arrange a private channel. Include the affected image and version or commit,
the component involved, the security impact, and steps to reproduce. Never put
secrets or exploit details for an unpatched issue in a public issue.
Non-sensitive dependency update requests can be public.

## Update policy

The intended security maintenance target is each image's newest stable
environment version, listed in the [image table](README.md#images). Historical
version tags/digests are for reproducibility, not a promise of backported fixes.
This community-maintained project provides no response-time or patch-time SLA.

- Dependabot proposes weekly action/base-image updates.
- Weekly clean CI builds detect dependency breakage without publishing.
- Maintainers review Zephyr, SDK, Rust, Ceedling/Ruby, Ubuntu/Debian and Python
  advisories at least monthly and before releases, scan candidate images, and
  issue versioned patch releases for required fixes.
- No scheduled job silently changes `latest`; maintainers explicitly promote a
  reviewed, validated release.
- Use protected branches/tags, `ghcr-release` environment reviewers, and minimal
  workflow token permissions. Do not enable secret-bearing PR workflows.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the update/release checklist and
[README.md](README.md) for digest pinning, user permissions and platform limits.
