"""Exercise local verification policy with synthetic downloads and a mocked gh."""

from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from desktop import verify_release


COMMIT = "abcd1234" * 5
ARCHIVES = ("OpenMLTools-linux-x64.zip", "OpenMLTools-macos-arm64.zip",
            "OpenMLTools-windows-x64.zip")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def report(subjects):
    result = {"verificationResult": {"statement": {"subject": subjects}}}
    return subprocess.CompletedProcess(["gh"], 0, stdout=json.dumps([result]).encode())


class VerifyReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="openmltools-verify-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.bundle = self.root / "OpenMLTools.sigstore.json"
        self.bundle.write_bytes(b'{"mock":true}')
        self.manifest = self.root / "SHA256SUMS.txt"
        for name in ARCHIVES:
            (self.root / name).write_bytes(name.encode())
        self.lines = [f"{digest(self.root / name)}  {name}\n" for name in ARCHIVES]
        self.manifest.write_bytes("".join(self.lines).encode())
        self.subjects = [{"name": name, "digest": {"sha256": digest(self.root / name)}}
                         for name in (*ARCHIVES, self.manifest.name)]
        mock = patch.object(verify_release.subprocess, "run", return_value=report(self.subjects))
        self.gh = mock.start()
        self.addCleanup(mock.stop)

    def invoke(self, *options, commit=COMMIT):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(io.StringIO()):
            status = verify_release.main([str(self.root), "--commit", commit, *options])
        if status:
            self.assertEqual(output.getvalue(), "")
        return status

    def test_all_files_and_policy(self):
        self.assertEqual(self.invoke(), 0)
        names = (self.manifest.name, *ARCHIVES)
        self.assertEqual(self.gh.call_count, len(names))
        for call, name in zip(self.gh.call_args_list, names):
            self.assertEqual(call.args[0], [
                "gh", "attestation", "verify", str(self.root / name),
                "--bundle", str(self.bundle),
                "--repo", "OpenMotorsportProject/OpenMLTools",
                "--signer-workflow", "OpenMotorsportProject/OpenMLTools/.github/workflows/desktop.yml",
                "--source-ref", "refs/heads/main",
                "--source-digest", COMMIT,
                "--deny-self-hosted-runners",
                "--predicate-type", "https://slsa.dev/provenance/v1",
                "--format", "json",
            ])
            self.assertTrue(call.kwargs["check"])
            self.assertFalse(call.kwargs.get("shell"))
            self.assertGreater(call.kwargs["timeout"], 0)

    def test_one_platform_only_needs_one_zip(self):
        (self.root / ARCHIVES[0]).unlink()
        (self.root / ARCHIVES[2]).unlink()
        self.assertEqual(self.invoke("--platform", "macos-arm64"), 0)
        self.assertEqual([Path(call.args[0][3]).name for call in self.gh.call_args_list],
                         [self.manifest.name, ARCHIVES[1]])
        self.assertEqual(self.invoke(), 1)

    def test_reject_invalid_commit_before_running_gh(self):
        for commit in ["main", COMMIT[:12], COMMIT + "0", "z" * 40, COMMIT + "\n"]:
            with self.subTest(commit=commit):
                self.assertEqual(self.invoke(commit=commit), 1)
        self.gh.assert_not_called()

    def test_require_canonical_manifest_even_for_one_platform(self):
        a, b, c = self.lines
        for bad in [a + b, a + a + c, b + a + c, a + b + c + c,
                    a + b + c.replace("OpenMLTools", "../OpenMLTools"),
                    a + b + c.replace("  ", " *"), a + b + c[:64].upper() + c[64:],
                    a + b + c.replace("\n", "\r\n")]:
            with self.subTest(manifest=bad):
                self.manifest.write_bytes(bad.encode())
                self.assertEqual(self.invoke("--platform", "linux-x64"), 1)
        self.gh.assert_not_called()

    def test_modified_and_swapped_files(self):
        first, second = (self.root / name for name in ARCHIVES[:2])
        a, b = first.read_bytes(), second.read_bytes()
        first.write_bytes(a + b"modified")
        self.assertEqual(self.invoke(), 1)
        first.write_bytes(b)
        second.write_bytes(a)
        self.assertEqual(self.invoke(), 1)
        self.manifest.write_bytes("".join(
            f"{digest(self.root / name)}  {name}\n" for name in ARCHIVES).encode())
        self.assertEqual(self.invoke(), 1)

    def test_all_four_signed_names_and_digests_required(self):
        a, b, c, manifest = self.subjects
        for subjects in [[a, b, c], [a, b, c, manifest, a], [a, b, b, manifest],
                         [a, b, dict(c, name="../" + c["name"]), manifest],
                         [dict(a, digest=b["digest"]), b, c, manifest]]:
            with self.subTest(subjects=subjects):
                self.gh.return_value = report(subjects)
                self.assertEqual(self.invoke("--platform", "linux-x64"), 1)

    def test_missing_or_multiple_bundles(self):
        self.bundle.unlink()
        self.assertEqual(self.invoke(), 1)
        self.bundle.write_bytes(b"{}\n{}\n")
        self.assertEqual(self.invoke(), 1)
        self.gh.assert_not_called()

    def test_unreasonable_bundle_size(self):
        self.bundle.write_bytes(b"{}" + b" " * 1_048_576)
        self.assertEqual(self.invoke(), 1)
        self.gh.assert_not_called()

    def test_symlinks(self):
        for path in [self.bundle, self.manifest, self.root / ARCHIVES[0]]:
            real = path.rename(path.with_suffix(".original"))
            try:
                path.symlink_to(real)
            except OSError as error:
                self.skipTest(f"Symlink creation unavailable: {error}")
            self.assertEqual(self.invoke(), 1)
            path.unlink()
            real.rename(path)
        self.gh.assert_not_called()

    def test_gh_failure_or_malformed_output(self):
        for error in [FileNotFoundError("gh"), subprocess.TimeoutExpired("gh", 90),
                      subprocess.CalledProcessError(1, "gh")]:
            self.gh.side_effect = error
            self.assertEqual(self.invoke(), 1)
        self.gh.side_effect = [report(self.subjects), subprocess.CalledProcessError(1, "gh")]
        self.assertEqual(self.invoke(), 1)
        self.gh.side_effect = None
        self.gh.return_value.stdout = b"[]"
        self.assertEqual(self.invoke(), 1)

    def test_reject_change_during_verification(self):
        def change(*args, **kwargs):
            self.manifest.write_bytes(b"changed")
            return report(self.subjects)

        self.gh.side_effect = change
        self.assertEqual(self.invoke(), 1)
