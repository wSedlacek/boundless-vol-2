"""Exercise the checked-in settle action against disposable Git checkouts."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from tools import azahar_owner

ROOT = Path(__file__).resolve().parents[2]


class SettleCleanupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.main = Path(temp.name) / "main"
        self.linked = Path(temp.name) / "linked tree"
        self.main.mkdir()

        def git(*args):
            subprocess.run(["git", *args], cwd=self.main, check=True, capture_output=True)

        git("init", "-q")
        (self.main / "tools").mkdir()
        shutil.copy(ROOT / "tools/clean_worktree.py", self.main / "tools")
        shutil.copy(ROOT / "tools/azahar_owner.py", self.main / "tools")
        (self.main / "build/host").mkdir(parents=True)
        (self.main / "build/host/tracked").touch()
        (self.main / ".gitignore").write_text("build/\nweb/node_modules/\nrelay/target/\n")
        git("add", ".")
        git("add", "-f", "build/host/tracked")
        git("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-m", "fixture")
        git("worktree", "add", "--detach", str(self.linked))
        scripts = json.loads((ROOT / "t3.json").read_text())["scripts"]
        action, = [script for script in scripts if script.get("runOnSettle")]
        self.command = shlex.split(action["command"])

    def test_replay_owners_require_matching_worktree_and_settled_thread(self):
        root = self.linked.resolve()
        rows = [{"threadId": name, "settled": name != "active"} for name in ("one", "two", "active")]
        env = {"T3CODE_WORKTREE_PATH": str(root), "T3CODE_CLI_PATH": "t3"}
        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(azahar_owner.sys, "platform", "darwin"),
            mock.patch.object(subprocess, "check_output", return_value=json.dumps(rows)),
            mock.patch.object(subprocess, "run") as run,
        ):
            run.return_value.returncode = 0
            azahar_owner.settle_azahar(root, True)
            self.assertIn("--dry-run", run.call_args.args[0])
            self.assertEqual(run.call_args.kwargs["input"].splitlines(),
                             [azahar_owner.replay_owner(root, name) for name in ("one", "two")])
            os.environ["T3CODE_THREAD_ID"] = "two"
            azahar_owner.settle_azahar(root, False)
            self.assertEqual(run.call_args.kwargs["input"], azahar_owner.replay_owner(root, "two"))
            self.assertNotEqual(run.call_args.kwargs["input"], azahar_owner.replay_owner(self.main, "two"))
            run.reset_mock()
            azahar_owner.settle_azahar(self.main, False)
            run.assert_not_called()
            os.environ["T3CODE_THREAD_ID"] = "active"
            azahar_owner.settle_azahar(root, False)
            self.assertEqual(run.call_count, 1)
            self.assertIn("pgrep", run.call_args.args[0][0])

    def test_only_generated_products_are_removed(self):
        remove = ["build/nds/game.nds", "build/project/a.o", "build/cia-variants/a.cia",
                  "build/cia-backups/cia.old/a.cia", "build/replays/apps/debug.cxi",
                  "build/texcache-cache/texcache-abc.bin", "build/unwritten/a.pak",
                  "build/release/a.xdelta", "build/headless_tmp/run_1/tmp",
                  "build/handoff.json", "web/node_modules/pkg/index.js", "relay/target/lib"]
        keep = ["web/dist/local.txt", "build/host/tracked", "build/save-collection/game.sav", "build/replays/test.png",
                "build/workspaces/game.dsv", "build/clip_roms/.git/config", "build/debug.py", "output/release", "roms/base.nds",
                "patches/local/source.c", "web/src/changes.ts"]
        for name in remove + keep:
            path = self.linked / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        subprocess.run(self.command + ["--dry-run"], cwd=self.linked, check=True, capture_output=True)
        self.assertTrue(all((self.linked / name).exists() for name in remove))
        for _ in range(2):
            subprocess.run(self.command, cwd=self.linked, check=True, capture_output=True)
        self.assertFalse(any((self.linked / name).exists() for name in remove))
        self.assertTrue(all((self.linked / name).exists() for name in keep))

    def test_main_checkout_and_symlink_targets_are_safe(self):
        sentinel = self.main / "build/nds/keep"
        sentinel.parent.mkdir()
        sentinel.touch()
        result = subprocess.run(self.command, cwd=self.main, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        (self.linked / "web").symlink_to(self.main / "build", target_is_directory=True)
        (self.linked / "build/nds").symlink_to(sentinel.parent, target_is_directory=True)
        (self.linked / "build/project").mkdir()
        (self.linked / "build/project/link").symlink_to(sentinel.parent, target_is_directory=True)
        (self.main / "replays/apps").mkdir(parents=True)
        (self.linked / "build/replays").symlink_to(self.main / "replays", target_is_directory=True)
        (self.main / "build/dist").mkdir()
        subprocess.run(self.command, cwd=self.linked, check=True, capture_output=True)
        self.assertTrue((self.main / "replays/apps").is_dir())
        self.assertTrue(sentinel.exists())
        self.assertTrue((self.main / "build/dist").exists())
        self.assertTrue((self.linked / "build/nds").is_symlink())
