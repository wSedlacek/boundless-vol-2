"""Verify tools/content_safety.py rejects prohibited ROMs, packages, paths, blobs, and secrets."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools.content_safety import scan_repository

ROOT = Path(__file__).resolve().parents[2]


class ContentSafetyTests(unittest.TestCase):
    def _init_repo(self) -> Path:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        repo = Path(temp.name)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        return repo

    def _stage(self, repo: Path, rel: str, content: bytes = b"ok") -> None:
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        subprocess.run(["git", "add", "-f", rel], cwd=repo, check=True)

    def test_current_repository_passes(self):
        self.assertEqual(scan_repository(ROOT), [])

    def test_rejects_prohibited_extensions_paths_binaries_size_and_secrets(self):
        repo = self._init_repo()
        self._stage(repo, "docs/clean.md", b"# Clean\n")
        self.assertEqual(scan_repository(repo), [])

        self._stage(repo, "game.nds", b"rom")
        self._stage(repo, "out.cia", b"cia")
        self._stage(repo, "save.sav", b"sav")
        self._stage(repo, "dump.narc", b"narc")
        self._stage(repo, "patches/local/private.c", b"int x;")
        self._stage(repo, "roms/base.bin", b"bin")
        self._stage(repo, "sub/arm9.bin", b"arm9")
        self._stage(repo, "leak.txt", b"token = ghp_" + b"A" * 24 + b"\n")
        self._stage(
            repo,
            "key.pem",
            b"-----BEGIN PRIVATE KEY-----\n" + b"M" * 40 + b"\n-----END PRIVATE KEY-----\n",
        )
        self._stage(repo, "big.bin", b"x" * 256)

        violations = scan_repository(repo, max_bytes=200)
        joined = "\n".join(violations)
        self.assertIn("Prohibited file type: game.nds", joined)
        self.assertIn("Prohibited file type: out.cia", joined)
        self.assertIn("Prohibited file type: save.sav", joined)
        self.assertIn("Prohibited file type: dump.narc", joined)
        self.assertIn("Prohibited path or private asset: patches/local/private.c", joined)
        self.assertIn("Prohibited path or private asset: roms/base.bin", joined)
        self.assertIn("Prohibited extracted-ROM binary: sub/arm9.bin", joined)
        self.assertIn("Possible GitHub token detected: leak.txt", joined)
        self.assertIn("Possible private key detected: key.pem", joined)
        self.assertIn("big.bin", joined)


if __name__ == "__main__":
    unittest.main()
