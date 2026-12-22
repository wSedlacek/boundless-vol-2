"""Keep the compiler gates closed and the documented commands real."""
from pathlib import Path
import re
import subprocess
import unittest
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]

# Warnings our own C may silence. Fix the code instead of adding to this list.
ALLOWED_SUPPRESSIONS = {
    # Shortens an upstream line; these flags come from the pinned port/common.mk.
    ("patches/port/0001-build-and-pak-system.patch", "-Wno-switch"),
    ("patches/port/0001-build-and-pak-system.patch", "-Wno-multichar"),
    # pl_mpeg.h is a single-header library, so port_fmv.c leaves parts of it unused.
    ("patches/port/0001-build-and-pak-system.patch", "-Wno-unused-function"),
}
SUPPRESSION = re.compile(r"-Wno-[\w=-]+|(?:GCC|clang) diagnostic ignored|(?<=\s)-w(?=\s)")


def tracked(*patterns):
    command = ["git", "ls-files", "-co", "--exclude-standard", "--", *patterns]
    names = subprocess.check_output(command, cwd=ROOT, text=True).splitlines()
    return [name for name in names if (ROOT / name).is_file()]


class BuildGuardrailTests(unittest.TestCase):
    def test_no_new_warning_suppressions(self):
        found = set()
        for name in tracked("patches/port/*.patch", "patches/pokebw2/*.patch", "compat/*/patches/*.patch",
                            "compat/*/src/*", "shared/*", "nds/*", "Makefile"):
            text = (ROOT / name).read_text(encoding="utf-8", errors="replace")
            if name.endswith(".patch"):
                text = "\n".join(line[1:] for line in text.splitlines() if line.startswith("+"))
            found |= {(name, match) for match in SUPPRESSION.findall(text)}
        self.assertEqual(found - ALLOWED_SUPPRESSIONS, set())

    def test_warnings_are_errors(self):
        nds = (ROOT / "nds/Makefile").read_text(encoding="utf-8")
        self.assertRegex(nds, r"(?m)^NDS_CFLAGS := .*-Wall -Wextra -Werror\b")
        self.assertIn("$$(ARM_LD) --fatal-warnings", nds)
        port = (ROOT / "patches/port/0001-build-and-pak-system.patch").read_text(encoding="utf-8")
        self.assertIn("\n+  PORT_CFLAGS += -Werror\n", port)
        self.assertIn("-Wl,--fatal-warnings", port)

    def test_documented_make_targets_exist(self):
        makefiles = "\n".join((ROOT / name).read_text(encoding="utf-8") for name in ("Makefile", "nds/Makefile"))
        rules = re.findall(r"(?m)^([a-z0-9][\w -]*):(?!=)", makefiles)
        targets = {name for rule in rules for name in rule.split()}
        missing = set()
        for name in tracked("*.md", ".github/*.yml"):
            text = (ROOT / name).read_text(encoding="utf-8")
            commands = re.findall(r"`make ([a-z0-9][a-z0-9-]*)", text)
            code = text if name.endswith(".yml") else "\n".join(re.findall(r"(?ms)^\s*```.*?^\s*```", text))
            commands += re.findall(r"(?m)^\s*(?:run: )?make ([a-z0-9][a-z0-9-]*)", code)
            missing |= {(name, target) for target in commands if target not in targets}
        self.assertEqual(missing, set())

    def test_documentation_links_resolve(self):
        missing = set()
        for name in tracked("*.md", ":!3ds_port"):
            text = re.sub(r"(?ms)^\s*```.*?^\s*```", "", (ROOT / name).read_text(encoding="utf-8"))
            for link in re.findall(r"\]\(([^)#?\s]+)", text):
                if ":" not in link and not ((ROOT / name).parent / unquote(link)).exists():
                    missing.add((name, link))
        self.assertEqual(missing, set())


if __name__ == "__main__":
    unittest.main()
