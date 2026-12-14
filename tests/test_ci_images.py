import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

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

    def test_shared_changes_rebuild_all_images(self):
        self.assertEqual(
            ci.affected_images([".github/actions/build-image/action.yml"]), list(ci.SUFFIXES)
        )

    def test_documentation_does_not_trigger_image_builds(self):
        self.assertEqual(ci.affected_images([
            "README.md",
            "images/embedded-c-dev/README.md",
            ".github/actions/build-image/README.md",
        ]), [])
        self.assertEqual(ci.matrix_for([]), {"include": []})

    def test_release_skips_when_only_version_or_other_images_changed(self):
        def git(*args):
            subprocess.run(["git", *args], cwd=ci.ROOT, check=True, capture_output=True)

        def commit(path, text):
            file = ci.ROOT / path
            file.write_text(text)
            git("add", path)
            git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-m", "x")

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(ci, "ROOT", Path(tmp)):
            git("init", "-q")
            (Path(tmp) / "images/pico-dev").mkdir(parents=True)
            (Path(tmp) / "images/stm32-dev").mkdir(parents=True)
            commit("images/pico-dev/version", "1.0.0")
            git("tag", "pico-dev/v1.0.0")
            self.assertTrue(ci.release_changed("pico-dev", "pico-dev/v1.0.0"))
            commit("images/stm32-dev/Dockerfile", "a")
            commit("images/pico-dev/version", "1.0.1")
            git("tag", "pico-dev/v1.0.1")
            self.assertFalse(ci.release_changed("pico-dev", "pico-dev/v1.0.1"))
            commit("images/pico-dev/Dockerfile", "b")
            git("tag", "pico-dev/v1.0.2")
            self.assertTrue(ci.release_changed("pico-dev", "pico-dev/v1.0.2"))

    def test_each_selected_image_gets_two_native_platforms(self):
        rows = ci.matrix_for(["embedded-rust-dev"])["include"]
        self.assertEqual([row["architecture"] for row in rows], ["amd64", "arm64"])
        self.assertEqual({row["image"] for row in rows}, {"embedded-rust-dev"})

    def test_version_suffix_must_match_toolchain(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            image = root / "images" / "embedded-rust-dev"
            image.mkdir(parents=True)
            (image / "Dockerfile").write_text("ARG RUST_VERSION=1.100.1\n")
            (image / "version").write_text("1.0.0-rust1.100.1\n")
            self.assertEqual(ci.version_for("embedded-rust-dev", root), "1.0.0-rust1.100.1")
            (image / "version").write_text("1.0.0-rust1.99.0\n")
            with self.assertRaisesRegex(ValueError, "version must"):
                ci.version_for("embedded-rust-dev", root)


if __name__ == "__main__":
    unittest.main()
