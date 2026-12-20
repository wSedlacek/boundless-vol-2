"""Check the published walkthrough in reading order, including lazy-loaded packs."""

import json
import re
import unittest
from pathlib import Path
from zipfile import ZipFile


SNAPSHOT = Path(__file__).resolve().parents[2] / 'data/guide/guide_assets.zip'


def chapter(archive, url):
    data = json.loads(archive.read('public/' + url))
    blocks = data['blocks']
    for pack in data.get('packs', []):
        start = pack['start']
        blocks[start:start + pack['count']] = json.loads(archive.read('public/' + pack['url']))
    return re.sub(r'data-vb="(\d+)"', lambda m: blocks[int(m[1])], data['shell'])


class GuideChronology(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(SNAPSHOT) as archive:
            meta = json.loads(archive.read('generated/meta.json'))
            cls.chapters = {
                s['id']: chapter(archive, s['chunkUrl'])
                for s in meta['guideSections'] if re.fullmatch(r'ch-\d+', s['id'])
            }
            cls.maps = json.loads(archive.read('public/' + meta['data']['core']))['MAPS_META']
            cls.anchors = json.loads(archive.read('public/' + meta['data']['idMap']))
            cls.shiny = set(meta['shinyKeys'])

    def ordered(self, number, *markers):
        page = self.chapters[f'ch-{number}']
        previous = -1
        for marker in markers:
            position = page.find(marker)
            self.assertGreater(position, previous, f'Chapter {number}: missing or early {marker}')
            previous = position

    def test_story_gates(self):
        self.ordered(1, 'STAGE 1.4<', 'id="mb-tr-169"', 'id="zone-614"', 'Pledge Grove (Early Forest)',
                     'STAGE 1.5<', 'id="zone-436"', 'id="mb-tr-821"', 'id="zone-489"',
                     'Aspertia Gym Trainers (2)', 'id="boss-cheren"')
        self.ordered(2, 'id="zone-455"', 'id="mb-tr-822"', 'id="zone-502"', 'id="boss-roxie"',
                     'id="ev-448-e3"', 'id="zone-566"', 'id="mb-tr-867"')
        self.ordered(4, 'id="zone-64"', 'id="mb-tr-359"', 'id="zone-585"', 'id="mb-tr-823"')
        self.ordered(5, 'id="boss-clay"', 'id="zone-191"', 'id="mb-tr-372"', 'id="zone-505"', 'id="zone-504"')
        self.ordered(8, 'id="zone-350"', 'id="mb-tr-857"', 'id="boss-marlon"', 'id="zone-474"', 'id="zone-463"')
        self.ordered(10, 'id="zone-90614"', 'STAGE 10.3<', 'id="zone-616"')
        self.ordered(12, 'id="zone-1109"', 'id="mb-tr-1081"', 'id="boss-falkner"', 'id="zone-1036"',
                     'id="zone-1113"', 'id="zone-1037"', 'id="zone-1123"', 'id="boss-bugsy"', 'id="zone-1120"')
        self.ordered(13, 'id="mb-tr-1271"', 'id="zone-1207"', 'id="zone-1208"')

    def test_gym_rooms(self):
        for zone, room in self.maps.items():
            if not room.get('ba'):
                continue
            with self.subTest(room=room['t']):
                anchor = f'zone-{zone}'
                section = self.anchors[anchor].split(':')[0]
                page = self.chapters[section]
                start = f'data-gym-layout="{zone}"'
                self.assertEqual(page.count(start), 1)
                leader = page.index(f'id="{room["ba"]}"')
                self.assertLess(page.index(start), leader)
                floor = page.split(start)[1].split('data-gym-layout=')[0]
                for pin in room['p']:
                    if pin['k'] == 'trainer' and f'data-tid="{pin["id"]}"' in page:
                        self.assertIn(f'data-tid="{pin["id"]}"', floor)
                if f'data-gym-zone="{zone}"' in page:
                    self.assertIn(f'data-gym-zone="{zone}"', floor)
                    self.assertLess(page.index(f'data-gym-zone="{zone}"'), leader)

    def test_trainers_follow_their_map(self):
        for name, page in self.chapters.items():
            current = None
            for match in re.finditer(r'id="zone-(\d+)"|id="tr-z(\d+)-(\d+)"', page):
                if match[1]:
                    current = match[1]
                else:
                    self.assertEqual(current, match[2], f'{name}: misplaced trainer {match[3]}')

    def test_all_encounters_once(self):
        self.assertEqual(len(self.chapters), 13)
        ids = re.findall(r'id="enc-card-(\d+)"', ''.join(self.chapters.values()))
        self.assertCountEqual(map(int, ids), range(219))

    def test_encounter_copy(self):
        pages = ''.join(self.chapters.values())
        for text in ('called out on the area map', 'kept out of wild tables',
                     'guidebook legendary/gift spread', 'keep every pin crisp',
                     'Divided into two full-size maps for readability'):
            self.assertEqual(pages.count(text), 0, text)
        self.assertGreater(pages.count('One-time encounter'), 0)
        self.assertGreater(pages.count('One-time gift'), 0)

    def test_guaranteed_shiny_sprites(self):
        self.assertRegex(''.join(self.chapters.values()), r'data-mon="130_f0"(?! data-mon-shiny)')
        for chapter_id, anchor, expected in [
            ('ch-12', 'static-130-0', ['130_f0', '130_f1']),
            ('ch-10', 'static-612-0', ['612_f0']),
            ('ch-10', 'gift-443-0', ['443_f0', '445_f0', '445_f1']),
        ]:
            card = self.chapters[chapter_id].split(f'id="{anchor}"')[1].split('</article>')[0]
            for key in expected:
                self.assertIn(key, self.shiny)
                self.assertIn(f'data-mon="{key}" data-mon-shiny="1"', card)
