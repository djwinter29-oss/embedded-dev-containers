from contextlib import chdir, redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import textwrap
import unittest
from unittest import mock
from urllib.error import HTTPError

spec = importlib.util.spec_from_file_location(
    "ci_images", Path(__file__).resolve().parents[1] / "scripts" / "ci-images.py"
)
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)


class ImageSelectionTests(unittest.TestCase):
    def test_image_changes_do_not_rebuild_other_images(self):
        for path in (
            "images/embedded-c-dev/Gemfile.lock",
            "tests/embedded-c-smoke/src/control.c",
            "scripts/validate-embedded-c.sh",
        ):
            with self.subTest(path=path):
                self.assertEqual(ci.affected_images([path]), ["embedded-c-dev"])

    def test_python_tool_changes_rebuild_all_consumers(self):
        for path in ("tests/python-smoke/test_smoke.py", "scripts/validate-python.sh"):
            with self.subTest(path=path):
                self.assertEqual(ci.affected_images([path]), list(ci.IMAGES))

    def test_c_tool_changes_rebuild_only_c_consumers(self):
        for path in ("tests/c-tools-smoke/main.c", "scripts/validate-c-tools.sh"):
            with self.subTest(path=path):
                self.assertEqual(
                    ci.affected_images([path]),
                    [name for name in ci.IMAGES if name != "embedded-rust-dev"],
                )

    def test_shared_changes_rebuild_all_images(self):
        self.assertEqual(
            ci.affected_images([".github/actions/build-image/action.yml"]), list(ci.IMAGES)
        )

    def test_documentation_does_not_trigger_image_builds(self):
        self.assertEqual(ci.affected_images([
            "README.md",
            "images/embedded-c-dev/README.md",
            ".github/actions/build-image/README.md",
        ]), [])
        self.assertEqual(ci.matrix_for([]), {"include": []})

    def test_each_selected_image_gets_two_native_platforms(self):
        rows = ci.matrix_for(["embedded-rust-dev"])["include"]
        self.assertEqual([row["architecture"] for row in rows], ["amd64", "arm64"])
        self.assertEqual({row["image"] for row in rows}, {"embedded-rust-dev"})


class ReleaseTests(unittest.TestCase):
    def test_stable_repository_tag_format(self):
        self.assertEqual(ci.release_version("v1.2.3"), "1.2.3")
        self.assertEqual(ci.release_version("v0.1.0"), "0.1.0")
        for tag in ("1.2.3", "v01.2.3", "v1.02.3", "v1.2.03", "v1.2",
                    "v1.2.3-rc1", "v1.2.3+build", "pico-dev/v1.2.3", "main", ""):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                ci.release_version(tag)

    def test_release_selects_all_twelve_builds_without_path_filtering(self):
        result = subprocess.run(
            ["python3", str(ci.ROOT / "scripts/ci-images.py"), "release", "v1.2.3"],
            check=True, capture_output=True, text=True,
            env={key: value for key, value in os.environ.items() if key != "GITHUB_OUTPUT"},
        )
        outputs = dict(line.split("=", 1) for line in result.stdout.splitlines())
        self.assertEqual(outputs["version"], "1.2.3")
        self.assertEqual(json.loads(outputs["images"]), list(ci.IMAGES))
        rows = json.loads(outputs["matrix"])["include"]
        self.assertEqual(len(rows), 12)
        self.assertEqual(
            {(row["image"], row["architecture"]) for row in rows},
            {(name, arch) for name in ci.IMAGES for arch in ("amd64", "arm64")},
        )

    def test_shared_release_and_development_oci_versions(self):
        revision = "a" * 40
        for name in ci.IMAGES:
            with self.subTest(image=name):
                release = ci.image_metadata(name, revision, "OWNER", "v1.2.3")
                development = ci.image_metadata(name, revision, "OWNER")
                self.assertEqual(release["version"], "1.2.3")
                self.assertEqual(release["revision"], revision)
                self.assertEqual(release["image"], f"ghcr.io/owner/{name}")
                self.assertEqual(development["version"], f"dev-{revision[:12]}")

    def test_documentation_annotations_enforce_image_commit_and_ghcr_limit(self):
        revision = "a" * 40
        url = f"https://github.com/owner/repo/blob/{revision}/images/pico-dev/README.md"
        with mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": "owner/repo"}):
            valid = {
                "org.opencontainers.image.description": url.ljust(512),
                "org.opencontainers.image.documentation": url,
            }
            self.assertEqual(ci.image_annotations("pico-dev", revision, valid), valid)
            for key, value in (
                ("org.opencontainers.image.description", url.ljust(513)),
                ("org.opencontainers.image.description", "No image guide"),
                ("org.opencontainers.image.description", url + "\nUnexpected line"),
                ("org.opencontainers.image.documentation", "https://github.com/owner/repo"),
                ("org.opencontainers.image.documentation", url.replace("pico-dev", "stm32-dev")),
                ("org.opencontainers.image.documentation", url.replace(revision, "main")),
            ):
                with self.subTest(field=key, value=value), self.assertRaises(ValueError):
                    ci.image_annotations("pico-dev", revision, {**valid, key: value})


class PublicationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.enterContext(chdir(temporary.name))
        self.enterContext(mock.patch.dict(os.environ, {
            "GITHUB_REPOSITORY_OWNER": "OWNER", "GITHUB_REPOSITORY": "OWNER/repo",
        }))
        self.directory = Path("digests")
        self.directory.mkdir()
        self.revision = "a" * 40
        self.platforms = {"linux/amd64": "sha256:" + "1" * 64,
                          "linux/arm64": "sha256:" + "2" * 64}
        self.index = {"manifests": [
            {"platform": {"os": "linux", "architecture": platform.split("/")[1]},
             "digest": digest}
            for platform, digest in self.platforms.items()
        ]}
        for name in ci.IMAGES:
            for platform, digest in self.platforms.items():
                architecture = platform.split("/")[1]
                record = {
                    "image": f"ghcr.io/owner/{name}", "architecture": architecture,
                    "version": "1.2.3", "revision": self.revision, "digest": digest,
                    "annotations": self.annotations_for(name),
                }
                (self.directory / f"{name}-{architecture}.json").write_text(json.dumps(record))

    def annotations_for(self, name):
        url = f"https://github.com/OWNER/repo/blob/{self.revision}/images/{name}/README.md"
        return {
            "org.opencontainers.image.description": f"{name}. README: {url}",
            "org.opencontainers.image.documentation": url,
        }

    def index_for(self, name):
        return {**self.index, "annotations": self.annotations_for(name)}

    def test_github_release_creation_only_on_not_found(self):
        with mock.patch.dict(os.environ, {
            "GITHUB_API_URL": "https://api.github.com", "GH_TOKEN": "test-token",
        }):
            for status in (404, 401, 403, 429, 500):
                error = HTTPError("https://api.github.com/example", status, "test", {}, None)
                with self.subTest(status=status), mock.patch.object(
                    ci, "urlopen", side_effect=error
                ), mock.patch.object(ci.subprocess, "run") as gh:
                    if status == 404:
                        ci.publish_github_release("v1.2.3")
                        gh.assert_called_once_with([
                            "gh", "release", "create", "v1.2.3", "--verify-tag",
                            "--title", "v1.2.3", "--notes-file", "release-notes.md",
                            "release-manifest.json",
                        ], check=True)
                    else:
                        with self.assertRaises(HTTPError):
                            ci.publish_github_release("v1.2.3")
                        gh.assert_not_called()

    def test_existing_github_release_preserves_notes_and_checks_assets(self):
        Path("release-manifest.json").write_text('{"revision": "abc"}\n')
        Path("release-notes.md").write_text("Generated notes\n")
        release = {"draft": False, "prerelease": False, "body": "Existing notes", "assets": []}

        def response():
            result = mock.MagicMock()
            result.__enter__.return_value = io.StringIO(json.dumps(release))
            return result

        def download(command, check):
            if command[2] == "download":
                name = command[command.index("--pattern") + 1]
                directory = Path(command[command.index("--dir") + 1])
                (directory / name).write_bytes(Path(name).read_bytes())

        with mock.patch.dict(os.environ, {
            "GITHUB_API_URL": "https://api.github.com", "GH_TOKEN": "test-token",
        }), mock.patch.object(ci, "urlopen", side_effect=lambda *args, **kwargs: response()), \
                mock.patch.object(ci.subprocess, "run", side_effect=download) as gh, \
                redirect_stdout(io.StringIO()):
            ci.publish_github_release("v1.2.3")
            gh.assert_called_once_with([
                "gh", "release", "upload", "v1.2.3",
                "release-manifest.json", "release-notes.md",
            ], check=True)

            release["assets"] = [{"name": "release-manifest.json"}, {"name": "release-notes.md"}]
            gh.reset_mock()
            ci.publish_github_release("v1.2.3")
            self.assertEqual(gh.call_count, 2)
            self.assertTrue(all(call.args[0][2] == "download" for call in gh.call_args_list))

            def conflicting_download(command, check):
                download(command, check)
                if command[command.index("--pattern") + 1] == "release-manifest.json":
                    Path(command[command.index("--dir") + 1], "release-manifest.json").write_text(
                        '{"revision": "different"}'
                    )

            gh.reset_mock(side_effect=True)
            gh.side_effect = conflicting_download
            with self.assertRaisesRegex(ValueError, "existing release-manifest.json differs"):
                ci.publish_github_release("v1.2.3")
            self.assertTrue(all(call.args[0][2] != "upload" for call in gh.call_args_list))

            release["assets"] = [{"name": "release-notes.md"}]

            def conflicting_notes(command, check):
                download(command, check)
                Path(command[command.index("--dir") + 1], "release-notes.md").write_text(
                    "Different notes\n"
                )

            gh.reset_mock(side_effect=True)
            gh.side_effect = conflicting_notes
            with self.assertRaisesRegex(ValueError, "existing release-notes.md differs"):
                ci.publish_github_release("v1.2.3")
            self.assertTrue(all(call.args[0][2] != "upload" for call in gh.call_args_list))

            release["body"] = "Generated notes\n"
            release["assets"] = []
            gh.reset_mock(side_effect=True)
            ci.publish_github_release("v1.2.3")
            gh.assert_called_once_with([
                "gh", "release", "upload", "v1.2.3", "release-manifest.json",
            ], check=True)

            for field in ("draft", "prerelease"):
                release[field] = True
                gh.reset_mock()
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, "published"):
                    ci.publish_github_release("v1.2.3")
                gh.assert_not_called()
                release[field] = False

    def test_missing_or_mismatched_candidate_prevents_publication(self):
        path = self.directory / "zephyr-dev-amd64.json"
        original = json.loads(path.read_text())
        for key, value in (("image", "ghcr.io/other/zephyr-dev"), ("architecture", "arm64"),
                           ("version", "1.2.4"), ("revision", "b" * 40),
                           ("digest", "not-a-digest")):
            with self.subTest(field=key):
                path.write_text(json.dumps({**original, key: value}))
                with mock.patch.object(ci, "registry_manifest") as registry:
                    with self.assertRaises(ValueError):
                        ci.publish_release("v1.2.3", self.revision, self.directory)
                    registry.assert_not_called()
        path.unlink()
        with mock.patch.object(ci, "registry_manifest") as registry:
            with self.assertRaises(FileNotFoundError):
                ci.publish_release("v1.2.3", self.revision, self.directory)
            registry.assert_not_called()

    def test_conflict_in_last_image_prevents_all_stable_writes(self):
        conflict = {"manifests": []}
        with mock.patch.object(ci, "registry_manifest", side_effect=[
            *([None] * 5), ("sha256:" + "3" * 64, conflict),
        ]), mock.patch.object(ci.subprocess, "run") as docker:
            with self.assertRaisesRegex(ValueError, "already exists with different images"):
                ci.publish_release("v1.2.3", self.revision, self.directory)
            docker.assert_not_called()

    def test_publish_uses_exact_validated_digests_and_records_all_images(self):
        digest = "sha256:" + "3" * 64
        with mock.patch.object(ci, "registry_manifest", side_effect=[
            *([None] * 6), *((digest, self.index_for(name)) for name in ci.IMAGES),
        ]), mock.patch.object(ci.subprocess, "run") as docker, redirect_stdout(io.StringIO()):
            ci.publish_release("v1.2.3", self.revision, self.directory)
        self.assertEqual(docker.call_count, 6)
        for call, name in zip(docker.call_args_list, ci.IMAGES):
            image = f"ghcr.io/owner/{name}"
            expected = ["docker", "buildx", "imagetools", "create", "--tag", f"{image}:1.2.3"]
            for key, value in self.annotations_for(name).items():
                expected.extend(["--annotation", f"index:{key}={value}"])
            expected.extend(f"{image}@{value}" for value in self.platforms.values())
            self.assertEqual(call.args[0], expected)
        manifest = json.loads(Path("release-manifest.json").read_text())
        self.assertEqual(manifest["version"], "1.2.3")
        self.assertEqual(manifest["revision"], self.revision)
        self.assertEqual(set(manifest["images"]), set(ci.IMAGES))
        for record in manifest["images"].values():
            self.assertEqual(record["digest"], digest)
            self.assertEqual(record["platforms"], self.platforms)

    def test_identical_existing_manifests_allow_failed_job_retry(self):
        with mock.patch.object(ci, "registry_manifest", side_effect=lambda image, version: (
            "sha256:" + "3" * 64, self.index_for(image.rsplit("/", 1)[1])
        )), mock.patch.object(ci.subprocess, "run") as docker, redirect_stdout(io.StringIO()):
            ci.publish_release("v1.2.3", self.revision, self.directory)
            docker.assert_not_called()

    def test_latest_is_promoted_only_after_all_versions_are_verified(self):
        digest = "sha256:" + "3" * 64
        with mock.patch.object(ci, "registry_manifest", side_effect=lambda image, version: (
            digest, self.index_for(image.rsplit("/", 1)[1])
        )), mock.patch.object(ci.subprocess, "run") as docker, redirect_stdout(io.StringIO()):
            ci.publish_release("v1.2.3", self.revision, self.directory, promote_latest=True)
        self.assertEqual(docker.call_count, 6)
        for call, name in zip(docker.call_args_list, ci.IMAGES):
            image = f"ghcr.io/owner/{name}"
            self.assertEqual(call.args[0][-3:], ["--tag", f"{image}:latest", f"{image}@{digest}"])

    def test_failed_manifest_verification_never_promotes_latest(self):
        with mock.patch.object(ci, "registry_manifest", side_effect=[
            *([None] * 6), ("sha256:" + "3" * 64, {"manifests": []}),
        ]), mock.patch.object(ci.subprocess, "run") as docker:
            with self.assertRaisesRegex(RuntimeError, "does not match validated platforms"):
                ci.publish_release("v1.2.3", self.revision, self.directory, promote_latest=True)
            self.assertEqual(docker.call_count, 1)
            self.assertNotIn("latest", " ".join(docker.call_args.args[0]))

    def test_existing_index_without_documentation_is_not_accepted_as_identical(self):
        with mock.patch.object(ci, "registry_manifest", return_value=(
            "sha256:" + "3" * 64, self.index
        )), mock.patch.object(ci.subprocess, "run") as docker:
            with self.assertRaisesRegex(ValueError, "already exists with different images"):
                ci.publish_release("v1.2.3", self.revision, self.directory)
            docker.assert_not_called()

    def test_platform_description_disagreement_prevents_publication(self):
        path = self.directory / "zephyr-dev-arm64.json"
        record = json.loads(path.read_text())
        record["annotations"]["org.opencontainers.image.description"] += " Extra text."
        path.write_text(json.dumps(record))
        with mock.patch.object(ci, "registry_manifest") as registry:
            with self.assertRaisesRegex(ValueError, "platform documentation annotations disagree"):
                ci.publish_release("v1.2.3", self.revision, self.directory)
            registry.assert_not_called()

    def test_only_registry_404_is_treated_as_missing(self):
        for status in (401, 403, 404, 429, 500):
            token_response = mock.MagicMock()
            token_response.__enter__.return_value = io.StringIO('{"token": "test-token"}')
            error = HTTPError("https://ghcr.io/example", status, "test", {}, None)
            with self.subTest(status=status), mock.patch.dict(os.environ, {
                "GITHUB_ACTOR": "test-actor", "GH_TOKEN": "test-token",
            }), mock.patch.object(ci, "urlopen", side_effect=[token_response, error]):
                if status == 404:
                    self.assertIsNone(ci.registry_manifest("ghcr.io/owner/image", "1.2.3"))
                else:
                    with self.assertRaises(HTTPError):
                        ci.registry_manifest("ghcr.io/owner/image", "1.2.3")

    def test_dev_publishes_only_recorded_validated_digests(self):
        name = "pico-dev"
        version = f"dev-{self.revision[:12]}"
        for arch in ("amd64", "arm64"):
            path = self.directory / f"{name}-{arch}.json"
            record = json.loads(path.read_text())
            record["version"] = version
            path.write_text(json.dumps(record))
        digest = "sha256:" + "3" * 64
        with mock.patch.object(ci, "registry_manifest", return_value=(
            digest, self.index_for(name)
        )), mock.patch.object(ci.subprocess, "run") as docker, redirect_stdout(io.StringIO()):
            ci.publish_dev(name, self.revision, self.directory)
        image = f"ghcr.io/owner/{name}"
        self.assertEqual(docker.call_count, 3)
        for call, (platform, value) in zip(docker.call_args_list[:2], self.platforms.items()):
            self.assertEqual(call.args[0], [
                "docker", "buildx", "imagetools", "create", "--prefer-index=false",
                "--tag", f"{image}:{version}-{platform.split('/')[1]}", f"{image}@{value}",
            ])
        expected = ["docker", "buildx", "imagetools", "create",
                    "--tag", f"{image}:{version}", "--tag", f"{image}:dev"]
        for key, value in self.annotations_for(name).items():
            expected.extend(["--annotation", f"index:{key}={value}"])
        expected.extend(f"{image}@{value}" for value in self.platforms.values())
        self.assertEqual(docker.call_args.args[0], expected)

    def test_dev_missing_or_mismatched_records_prevent_all_publication(self):
        name = "pico-dev"
        for path in (self.directory / f"{name}-amd64.json", self.directory / f"{name}-arm64.json"):
            with self.subTest(path=path.name), mock.patch.object(ci.subprocess, "run") as docker:
                with self.assertRaises(ValueError):
                    ci.publish_dev(name, self.revision, self.directory)
                docker.assert_not_called()
                record = json.loads(path.read_text())
                record["version"] = f"dev-{self.revision[:12]}"
                path.write_text(json.dumps(record))
        (self.directory / f"{name}-arm64.json").unlink()
        with mock.patch.object(ci.subprocess, "run") as docker:
            with self.assertRaises(FileNotFoundError):
                ci.publish_dev(name, self.revision, self.directory)
            docker.assert_not_called()


class CandidatePullTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        directory = Path(temporary.name)
        self.log = directory / "docker.log"
        docker = directory / "docker"
        docker.write_text(textwrap.dedent("""\
            #!/usr/bin/env python3
            import json, os, sys
            args = sys.argv[1:]
            with open(os.environ["DOCKER_LOG"], "a") as log:
                log.write(json.dumps(args) + "\\n")
            if args[:3] == ["buildx", "imagetools", "inspect"]:
                print(json.dumps({"mediaType": os.environ["MEDIA_TYPE"]}))
            elif args[:2] == ["image", "inspect"]:
                print(os.environ["PLATFORM"])
            elif args[0] == "pull" and os.environ.get("FAIL_PULL"):
                sys.exit(1)
            """))
        docker.chmod(0o755)
        jq = directory / "jq"
        jq.write_text(textwrap.dedent("""\
            #!/usr/bin/env python3
            import json, sys
            data = json.load(sys.stdin)
            sys.exit(data["mediaType"] != "application/vnd.oci.image.manifest.v1+json")
            """))
        jq.chmod(0o755)
        self.env = {
            **os.environ, "PATH": f"{directory}:{os.environ['PATH']}",
            "DOCKER_LOG": str(self.log), "IMAGE": "ghcr.io/owner/example",
            "IMAGE_NAME": "example", "ARCHITECTURE": "arm64", "DIGEST": "sha256:" + "1" * 64,
            "MEDIA_TYPE": "application/vnd.oci.image.manifest.v1+json", "PLATFORM": "linux/arm64",
        }
        action = (ci.ROOT / ".github/actions/build-image/action.yml").read_text()
        step = action.split("    - name: Pull candidate by digest\n", 1)[1]
        self.script = textwrap.dedent(step.split("      run: |\n", 1)[1].split("    - name:", 1)[0])

    def run_pull(self):
        return subprocess.run(["bash", "-c", self.script], env=self.env, capture_output=True, text=True)

    def test_pulls_and_tags_the_exact_digest(self):
        for arch in ("amd64", "arm64"):
            with self.subTest(architecture=arch):
                self.log.write_text("")
                self.env.update({"ARCHITECTURE": arch, "PLATFORM": f"linux/{arch}"})
                result = self.run_pull()
                self.assertEqual(result.returncode, 0, result.stderr)
                calls = [json.loads(line) for line in self.log.read_text().splitlines()]
                reference = f"{self.env['IMAGE']}@{self.env['DIGEST']}"
                self.assertEqual(calls[0], ["buildx", "imagetools", "inspect", reference, "--raw"])
                self.assertEqual(calls[1], ["pull", "--platform", f"linux/{arch}", reference])
                self.assertEqual(calls[2], ["tag", reference, "example:validation"])

    def test_rejects_invalid_candidate_before_validation(self):
        for changes in (
            {"DIGEST": "invalid"},
            {"MEDIA_TYPE": "application/vnd.docker.distribution.manifest.v2+json"},
            {"FAIL_PULL": "1"},
            {"PLATFORM": "linux/amd64"},
        ):
            with self.subTest(changes=changes):
                original = self.env.copy()
                self.env.update(changes)
                self.assertNotEqual(self.run_pull().returncode, 0)
                self.env = original


if __name__ == "__main__":
    unittest.main()
