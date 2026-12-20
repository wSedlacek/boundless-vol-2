"""Integration checks for source semantics and repeatable research imports.

Uses the hash-verified source cache (downloads pinned files if absent).
PYTHONPATH=. python3 -m unittest research.test_unbound_heartfelt
"""
import sqlite3
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from research.scripts.analyze_unbound_heartfelt import gather
from research.scripts.ingest_unbound_heartfelt import Importer, LOCK
from research.scripts.init_db import init_db


class ImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory=tempfile.TemporaryDirectory()
        cls.conn=init_db(cls.directory.name+'/research.sqlite')
        cls.conn.row_factory=sqlite3.Row
        with cls.conn:
            cls.conn.execute("INSERT INTO hacks(slug,name,base_game,base_gen,dex_gen_max,category) VALUES ('keep_me','Existing research','Black 2',5,5,'test')")
            importer=Importer(cls.conn);importer.load_sources();importer.heartfelt();importer.unbound()

    @classmethod
    def tearDownClass(cls):
        cls.conn.close();cls.directory.cleanup()

    def scalar(self,query,params=()):
        return self.conn.execute(query,params).fetchone()[0]

    def test_cardinalities_and_foreign_keys(self):
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM trainers WHERE hack_id=(SELECT id FROM hacks WHERE slug='heartfelt_gold')"),763)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM trainers WHERE hack_id=(SELECT id FROM hacks WHERE slug='pokemon_unbound')"),1962)
        self.assertEqual(self.conn.execute('PRAGMA foreign_key_check').fetchall(),[])
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM trainer_pokemon WHERE slot_index NOT BETWEEN 1 AND 6"),0)

    def test_corrupt_cache_is_rejected(self):
        entry=json.loads(LOCK.read_text())[0]
        with tempfile.TemporaryDirectory() as directory:
            cached=Path(directory)/entry['dataset_slug']/entry['source_path']
            cached.parent.mkdir(parents=True);cached.write_text('corrupt content')
            with patch('research.scripts.ingest_unbound_heartfelt.CACHE',Path(directory)):
                with self.assertRaisesRegex(ValueError,'checksum mismatch'):
                    Importer(self.conn).load_sources()

    def test_stat_orders_and_form_identity(self):
        rows=self.conn.execute("SELECT hp_new,atk_new,def_new,spa_new,spd_new,spe_new FROM species_changes WHERE species_name='Bulbasaur'").fetchall()
        self.assertEqual([tuple(r) for r in rows],[(45,49,49,65,65,45)]*2)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM species_changes WHERE species_name='Venusaur-Mega'"),1)
        self.assertEqual(self.scalar("SELECT tp.species_name FROM trainer_pokemon tp JOIN trainers t ON t.id=tp.trainer_id JOIN hacks h ON h.id=t.hack_id WHERE h.slug='heartfelt_gold' AND t.trainer_key='279' AND tp.slot_index=2"),'Alolan Raticate')

    def test_unknown_levels_and_mainline_prices_are_not_invented(self):
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM encounters WHERE hack_id=(SELECT id FROM hacks WHERE slug='pokemon_unbound') AND method='land' AND (min_level IS NOT NULL OR encounter_rate IS NOT NULL)"),0)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM item_availability WHERE location='Mainline baseline'"),0)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM item_availability WHERE obtain_method='historical_reference'"),0)

    def test_mode_specific_held_items_and_minimum_level_notes(self):
        row=self.conn.execute("SELECT t.trainer_key FROM trainer_pokemon tp JOIN trainers t ON t.id=tp.trainer_id JOIN hacks h ON h.id=t.hack_id WHERE h.slug='pokemon_unbound' AND tp.species_name='Simisage' AND t.difficulty_mode='Expert' AND tp.held_item='Flying Gem' AND json_extract(tp.notes,'$.heldItemModes') IS NOT NULL").fetchone()
        self.assertIsNotNone(row)
        actual=self.conn.execute("SELECT t.difficulty_mode,tp.held_item,json_extract(tp.notes,'$.levelSemantics') FROM trainer_pokemon tp JOIN trainers t ON t.id=tp.trainer_id WHERE t.trainer_key=? AND tp.species_name='Simisage' ORDER BY t.difficulty_mode",(row[0],)).fetchall()
        self.assertEqual([r[1] for r in actual],[None,'Flying Gem','Flying Gem',None])
        self.assertTrue(all(r[2]=='minimum' for r in actual))

    def test_report_cohorts_and_cap_direction(self):
        data=gather(self.conn)
        hf={r['cohort']:r['battles'] for r in data['battle_groups'] if r['hack']=='heartfelt_gold'}
        self.assertEqual(hf,{'Main / special':580,'Bonus':26,'Rematch':157})
        windows=data['cap_windows']
        self.assertIsNone(windows[0]['incoming_cap_on_guide_order'])
        self.assertEqual((windows[1]['incoming_cap_on_guide_order'],windows[1]['regular_ace'],windows[1]['bonus_ace'],windows[1]['cap_after_win']),(24,22,24,29))
        self.assertEqual(sum(r['battles'] for r in data['battle_groups'] if r['hack']=='pokemon_unbound'),1962)
        self.assertEqual(len(data['unbound_cap_windows']),8)
        self.assertEqual(data['unbound_cap_windows'][0]['vanilla_cap'],15)
        self.assertEqual(data['unbound_cap_windows'][0]['higher_difficulty_cap'],20)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM trainers WHERE hack_id=(SELECT id FROM hacks WHERE slug='pokemon_unbound') AND level_cap IS NOT NULL"),32)

    def test_z_repeat_import_preserves_other_hacks_and_counts(self):
        before=gather(self.conn)
        with self.conn:
            importer=Importer(self.conn);importer.load_sources();importer.heartfelt();importer.unbound()
        after=gather(self.conn)
        self.assertEqual(before['coverage'],after['coverage'])
        self.assertEqual(before['battle_groups'],after['battle_groups'])
        self.assertEqual(before,after)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM hacks WHERE slug='keep_me'"),1)
        self.assertEqual(self.conn.execute('PRAGMA foreign_key_check').fetchall(),[])


if __name__=='__main__':unittest.main()
