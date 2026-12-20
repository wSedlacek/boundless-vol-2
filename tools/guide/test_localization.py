import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.guide import localization as loc
from tools.guide.build_i18n_packs import TextExtractor


class LocalizationTest(unittest.TestCase):
    def setUp(self):
        self.key = "dict/example"
        self.unit = {
            "source": "Save {name}",
            "origins": ["src/Panel.svelte:4"],
            "targets": dict.fromkeys(loc.LANGS, "Guardar {name}"),
        }
        self.baseline = {self.key: loc.legacy_row(self.key, self.unit)}

    def state(self, reviews=None):
        return loc.assess(self.key, self.unit, "es", self.baseline, reviews or {})

    def test_stale_source_and_per_locale_edits(self):
        self.assertEqual(self.state(), "unknown")
        self.unit["targets"]["fr"] = "Sauvegarder {name}"
        self.assertEqual(self.state(), "unknown")
        self.unit["source"] = "Save and restart {name}"
        self.assertEqual(self.state(), "missing or stale review")
        reviews = {
            self.key: {
                "es": {
                    "sourceHash": loc.digest(self.unit["source"]),
                    "targetHash": loc.digest("Guardar {name}"),
                    "status": "approved",
                    "reviewer": "Test",
                }
            }
        }
        self.assertEqual(self.state(reviews), "approved")
        self.unit["targets"]["es"] += "!"
        self.assertEqual(self.state(reviews), "missing or stale review")
        self.unit["targets"]["es"] = None
        self.assertEqual(self.state(reviews), "missing or blank")

    def test_legacy_gap_cannot_hide_a_missing_translation(self):
        self.unit["targets"]["es"] = None
        self.baseline[self.key] = loc.legacy_row(self.key, self.unit)
        self.assertEqual(self.state(), "missing or blank")

    def test_scope_and_direct_messages(self):
        self.unit["origins"] = ["src/Panel.svelte:44"]
        self.assertEqual(self.state(), "unknown")
        self.unit["origins"].append("direct/src/example.ts:1")
        self.assertEqual(self.state(), "use t() for direct messages")

    def test_automated_audit_is_bound_to_scope_language_and_both_texts(self):
        def state():
            return loc.automated_state(self.key, self.unit, "es", record)

        record = [
            "structural",
            loc.audit_digest(self.key, self.unit, "es", "structural"),
        ]
        self.assertEqual(state(), "pending-audit/structural")
        self.assertIsNone(loc.automated_state(self.key, self.unit, "it", record))
        self.unit["origins"].append("src/Other.svelte:22")
        self.assertIsNone(state())
        self.unit["origins"].pop()
        self.unit["targets"]["es"] += "!"
        self.assertIsNone(state())
        self.unit["targets"]["es"] = "Guardar {name}"
        self.unit["source"] += "!"
        self.assertIsNone(state())

    def test_automation_cannot_hide_token_loss_direct_messages_or_risk(self):
        for source, translation, origin in [
            ("Save {name}", "Guardar", "guide"),
            ("Save", "Guardar", "direct/example.ts:1"),
            ("Reset save", "Borrar datos", "guide"),
            ("Name", "Name", "guide"),
            ("Quote “Hello”", "Cita “Hola”", "guide"),
        ]:
            self.unit.update(
                source=source, targets={"es": translation}, origins=[origin]
            )
            record = [
                "screened",
                loc.audit_digest(self.key, self.unit, "es", "screened"),
            ]
            self.assertIsNone(loc.automated_state(self.key, self.unit, "es", record))

    def test_chapter_briefings_require_localized_dialogue(self):
        source = "“Roxie leaves Toxic Spikes at your feet.”"
        for target, accepted in [
            ("«Hiedra esparce Púas Tóxicas a tus pies.»", True),
            (source, False),
            ("«Roxie leaves Toxic Spikes at your feet.»", False),
        ]:
            self.unit.update(source=source, targets={"es": target}, origins=["ch-2"])
            outcome = "unchanged" if source == target else "structural"
            record = [outcome, loc.audit_digest(self.key, self.unit, "es", outcome)]
            state = loc.automated_state(self.key, self.unit, "es", record)
            self.assertEqual(bool(state), accepted)

    def test_integrity(self):
        for token in [
            "{name}",
            "`build`",
            "42",
            "LiveSync",
            "TM04",
            "https://example.com/a",
            ".sav",
            "50%",
        ]:
            self.assertTrue(loc.validate("Use " + token, "Utiliza"))
        self.assertTrue(loc.validate("Use {a} {a}", "Utiliza {a}"))
        self.assertTrue(loc.validate("Save", "  "))
        self.assertTrue(loc.validate("Save", "[[T2]]"))
        self.assertIsNone(loc.validate("Use {a} {b}", "Utiliza {b} {a}"))
        self.assertIsNone(loc.validate("+Atk / −SpA · 1010", "+Atq / −Atq.Spé · 1010"))
        self.assertIsNone(loc.validate("+Spe / −SpD · 999", "+素早さ / −特防 · 999"))
        self.assertTrue(loc.validate("+Atk / −SpA · 1010", "+Atq / −Atq.Spé · 1011"))
        self.assertTrue(loc.validate("+Atk / −SpA · 1010", "+Vit / −Atq.Spé · 1010"))

    def test_component_and_script_extraction(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "src").mkdir()
            (root / "src/Test.svelte").write_text(
                '<button title="Button title" onclick={() => confirm("Really delete?")}>Remove account</button>'
                '<input placeholder="Search here" /><code>Do not translate</code>'
            )
            (root / "src/Test.ts").write_text('toast("New notification")')
            loc.write(root / "input.json", {})
            for lang in loc.LANGS:
                loc.write(root / f"public/i18n/{lang}.json", {})
            subprocess.run(
                [
                    "bun",
                    "scripts/localize.ts",
                    root / "input.json",
                    root / "result.json",
                    root,
                ],
                cwd=loc.WEB,
                check=True,
            )
            sources = loc.read(root / "result.json")["sources"]
            self.assertEqual(
                set(sources),
                {
                    "Button title",
                    "Really delete?",
                    "Remove account",
                    "Search here",
                    "New notification",
                },
            )
            self.assertTrue(sources["Really delete?"][0].startswith("direct/"))

    def test_html(self):
        parser = TextExtractor()
        parser.feed(
            '<code>keep()</code><img alt="Map" title="Open"><input placeholder="Search"><b aria-label="Close">Done</b>'
        )
        self.assertEqual(parser.texts, ["Map", "Open", "Search", "Close", "Done"])

    def test_drafts_are_isolated_and_review_bound(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            loc.write(root / "es.json", {})
            with (
                patch.multiple(loc, WORK=root / "work", DATA=root, OUT_DIR=root),
                patch.dict(
                    os.environ, I18N_TRANSLATOR_MODEL="A", I18N_EVALUATOR_MODEL="B"
                ),
                patch.object(
                    loc,
                    "request",
                    side_effect=[
                        {"translation": "Guardar"},
                        {"verdict": "pass", "errors": []},
                    ],
                ) as request,
            ):
                key = "text/" + loc.digest("Save")
                units = {
                    key: {
                        "source": "Save",
                        "origins": ["guide"],
                        "builtin": [],
                        "status": {"es": "missing or blank"},
                        "targets": {"es": None},
                    }
                }
                args = SimpleNamespace(
                    key=key, action="translate", limit=1, legacy=False
                )
                reviews = {}
                loc.process(args, ["es"], units, reviews)
                loc.process(args, ["es"], units, reviews)
                self.assertEqual(request.call_count, 1)
                self.assertEqual(loc.read(root / "es.json"), {})
                args.action = "apply"
                with self.assertRaises(SystemExit):
                    loc.process(args, ["es"], units, reviews)
                args.action = "evaluate"
                loc.process(args, ["es"], units, reviews)
                path = next((root / "work" / "es").glob("*.json"))
                draft = loc.read(path)
                self.assertFalse(loc.can_apply(draft, "Erase save"))
                self.assertFalse(loc.can_apply(dict(draft, translation="Otra"), "Save"))
                self.assertFalse(loc.can_apply(dict(draft, evaluator="A"), "Save"))
                self.assertFalse(
                    loc.can_apply(
                        dict(
                            draft, evaluation={"verdict": "needs_review", "errors": []}
                        ),
                        "Save",
                    )
                )
                args.action = "apply"
                loc.process(args, ["es"], units, reviews)
                self.assertEqual(loc.read(root / "es.json"), {"Save": "Guardar"})
                units[key]["targets"]["es"] = "Guardar"
                self.assertEqual(
                    loc.assess(key, units[key], "es", {}, reviews), "ai-reviewed"
                )
