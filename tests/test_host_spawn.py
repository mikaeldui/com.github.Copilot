import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class HostSpawnTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.spawn = self.directory / "flatpak-spawn"
        self.spawn.write_text(
            "#!/usr/bin/python3\n"
            "import json, os, sys\n"
            "fd = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--env-fd=')), None)\n"
            "print(json.dumps({'args': sys.argv[1:], "
            "'env': os.read(int(fd), 4096).decode() if fd else None}))\n"
        )
        self.spawn.chmod(0o755)
        self.helper = self.directory / "github-app-host-spawn"
        self.helper.write_text(
            (ROOT / "github-app-host-spawn").read_text().replace(
                "/usr/bin/flatpak-spawn", str(self.spawn)
            )
        )
        self.helper.chmod(0o755)

    def run_helper(self, args, suffix=b""):
        invocation = self.directory / "invocation"
        invocation.write_bytes(b"".join(os.fsencode(arg) + b"\0" for arg in args) + suffix)
        env = os.environ.copy()
        env["GITHUB_APP_FLATPAK_INVOCATION"] = str(invocation)
        return subprocess.run(
            [str(self.helper), "--flatpak-spawn"], env=env, capture_output=True, text=True
        )

    def test_forwards_arguments_without_losing_empty_values(self):
        result = self.run_helper([
            "--host", "--watch-bus", "--", "/tmp/github-app-host-spawn",
            "--exec", "--", "printf", "", "two words",
        ])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout)["args"],
            ["--host", "--watch-bus", "--", "printf", "", "two words"],
        )

    def test_passes_environment_as_file_descriptor(self):
        envfile = self.directory / "environment"
        envfile.write_bytes(b"SECRET=value\0")
        result = self.run_helper([
            "--host", "--", "/tmp/github-app-host-spawn",
            "--env-file", str(envfile), "--preserve-descendants", "--", "true",
        ])
        self.assertEqual(result.returncode, 0, result.stderr)
        forwarded = json.loads(result.stdout)
        self.assertEqual(forwarded["env"], "SECRET=value\0")
        self.assertTrue(forwarded["args"][1].startswith("--env-fd="))
        self.assertEqual(forwarded["args"][2:], ["--", "true"])

    def test_rejects_malformed_invocations(self):
        cases = [
            (["--host", "--", "/tmp/wrong", "--", "true"], b""),
            (["--host", "--", "/tmp/github-app-host-spawn", "--env-file"], b""),
            (["--host", "--", "/tmp/github-app-host-spawn", "--"], b""),
            (["--host", "--", "/tmp/github-app-host-spawn", "--", "true"], b"truncated"),
        ]
        for args, suffix in cases:
            with self.subTest(args=args, suffix=suffix):
                result = self.run_helper(args, suffix)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
