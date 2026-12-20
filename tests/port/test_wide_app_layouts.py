"""Production-renderer layout tests for Habitat, Town Map, Medal Box, Move Tutor, HoF, Mail, Naming, and Key System."""
from pathlib import Path
import json
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from tools.workspace import resolve_upstream_dir
from prepare_project import PATCHES, apply_patch


@unittest.skipUnless((resolve_upstream_dir('pokebw2') / '.git').exists(), 'bootstrap the pinned game for this production-source gate')
class WideAppLayoutTests(unittest.TestCase):
    def test_new_upper_screen_component_contracts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            commit = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
            sources = [
                ('src/app/pokedex/pokedex_habitat_graphic.c', ['sPokedexHabitatWideSub']),
                ('src/app/town_map/town_map_graphic.c', ['sTownMapWideSub']),
                ('src/app/medal_box/medal_box.c', ['sMedalBoxWideSub']),
                ('src/app/medal_box/medal_box_medal_info_viewer.c', ['sMedalInfoViewerWideSub']),
                ('src/app/name_input/name_input_graphic.c', ['sNameInputWideSub']),
                ('src/app/code_input/code_input.c', ['sCodeInputWideSub']),
                ('src/app/move_tutor/move_tutor_main.c', ['sMoveTutorWideMain']),
                ('src/app/hall_of_fame_pc/hall_of_fame_pc_main.c', ['sHallOfFamePCWideSub']),
                ('src/app/mail/mail_mailbox_main.c', ['sMailBoxWideSub']),
                ('src/app/mail/mail_view.c', ['sMailViewWideSub']),
                ('src/app/easy_chat/easy_chat_select_graphic.c', ['sEasyChatSelectWideSub']),
                ('src/app/easy_chat/easy_chat_input_view.c', ['sEasyChatInputWideSub']),
                ('src/app/unova_link/unova_link_key_system_graphic.c', ['sKeySystemWideMain']),
                ('src/app/trial_house/trial_house_award_graphic.c', ['sTrialHouseAwardWideMain']),
                ('src/app/mystery_gift/mystery_gift_mystery_graphic.c', ['sMysteryGiftWideMain']),
                ('src/app/pokemon_status/pokemon_status_system.c',
                 ['sStatusWideMoveUpper', 'sStatusWideRibbonListUpper', 'sStatusWideRibbonDetailUpper']),
                ('src/app/pokemon_select/pokemon_select_graphic.c', ['sPokemonSelectWideMain']),
                ('src/app/battle_recorder/battle_recorder_graphic.c', ['sBattleRecorderWideMain']),
                ('src/app/marine_tube/marine_tube_board_graphic.c', ['sMarineTubeBoardWideMain']),
                ('src/battle/view/view_upper_screen.c', ['sBattleUpperWideMain']),
                ('src/demo/evolution/evolution_graphic.c', ['sEvolutionDemoWideMain']),
                ('src/demo/egg/egg_graphic.c', ['sEggDemoWideMain']),
                ('src/app/dress_up_fitting/dress_up_fitting.c', ['sDressUpFittingWideSub']),
                ('src/tournament/world_tournament/world_tournament_list_graphic.c', ['sWorldTournamentListWideMain']),
                ('src/tournament/world_tournament/world_tournament_win_record_graphic.c', ['sWinRecordWideSub']),
                ('src/tournament/battle_subway/battle_subway_records.c', ['sBSubwayRecordsWideSub']),
                ('src/pokestar/pokestar_select_screen_graphic.c', ['sPokestarSelectScreenWideSub']),
                ('src/pokestar/pokestar_record_monitor_graphic.c', ['sPokestarRecordMonitorWideMain']),
                ('src/musical/musical_stage_acting.c', ['sMusicalStageActingWideMain']),
                ('src/pokestar/pokestar_count_graphic.c', ['sPokestarCountWideMain']),
                ('src/app/monolith/monolith_main.c', ['sMonolithWideMain']),
                ('src/app/unity_tower/unity_tower_floor_select_graphic.c', ['sUnityTowerFloorSelectWideSub']),
                ('src/wifi/note/note.c', ['sWifiNoteWideSub']),
                ('src/demo/ending/ending_the_end_graphic.c', ['sTheEndWideMain']),
                ('src/pokestar/pokestar_book_graphic.c', ['sPokestarBookWideMain']),
                ('src/field/event/event_season_banner.c', ['sSeasonBannerWideMain']),
                ('src/demo/title/title_boot_screens.c', ['sTitleBootScreensWideMain']),
                ('src/demo/ending/ending_staff_roll_main.c', ['sStaffRollWideMain']),
                ('src/musical/musical_shot_photo.c', ['sMusicalShotPhotoWideMain']),
                ('src/pokestar/pokestar_briefing.c', ['sPokestarBriefingWideMain']),
                ('src/app/geonet/geonet.c', ['sGeonetWideSub']),
                ('src/communication/xtransceiver/xtransceiver_microphone_test.c', ['sMicrophoneTestWideMain']),
                ('src/app/battle_recorder/battle_recorder_record_select_graphic.c', ['sBattleRecordSelectWideMain']),
                ('src/tournament/world_tournament/world_tournament_download_graphic.c', ['sWorldTournamentDownloadWideSub']),
                ('src/tournament/world_tournament/world_tournament_download_net_graphic.c',
                 ['sWorldTournamentDownloadNetWideMain']),
                ('src/tournament/battle_subway/battle_subway_wifi_battle_subway_graphic.c', ['sWifiBSubwayWideMain']),
                ('src/wifi/game_sync/game_sync_pdw_account_display.c', ['sPdwAccDisplayWideMain']),
                ('src/wifi/login/login_display.c', ['sWifiLoginPdwAccWideMain']),
                ('src/communication/world_trade/world_trade_title.c', ['sWorldTradeTitleWideSub']),
                ('src/communication/pokemon_trade/pokemon_trade_proc.c', ['sPokemonTradeWideMain']),
                ('src/app/spin_trade/spin_trade_main.c', ['sSpinTradeMainWideMain']),
                ('src/app/spin_trade/spin_trade_receipt.c', ['sSpinTradeReceiptWideMain']),
                ('src/app/drawing/drawing.c', ['sDrawingWideSub']),
                ('src/app/multiboot_parent/multiboot_parent_system.c',
                 ['sMultibootDataConvertWideMain', 'sMultibootMysteryWideMain']),
                ('src/communication/xtransceiver/local/local_graphic.c', ['sLocalXtransceiverWideMain']),
                ('src/communication/xtransceiver/comm/comm_game_camera_graphic.c',
                 ['sXtransceiverCommGameCameraWideMain']),
                ('src/communication/irc/irc_battle_menu.c', ['sIrcBattleMenuWideMain']),
                ('src/communication/irc/irc_battle_match.c', ['sIrcBattleMatchWideMain']),
                ('src/communication/irc/irc_compatibility_menu.c', ['sIrcCompatibilityMenuWideSub']),
                ('src/communication/irc/irc_compatibility_result.c', ['sIrcCompatibilityResultWideSub']),
                ('src/communication/irc/irc_rhythm_check.c', ['sIrcRhythmCheckWideSub']),
                ('src/communication/irc/irc_sync_check.c', ['sIrcSyncCheckWideSub']),
                ('src/communication/irc/irc_ranking.c', ['sIrcRankingWideMain']),
            ]
            extra = ['include/port_wide_layout.h', 'port/nitro/include/nitro_port_wide.h',
                     'port/nitro/src/port_render2d.c']
            all_files = [s for s, _ in sources] + extra
            for rel in all_files:
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                if rel.startswith('src/'):
                    path.write_bytes(subprocess.check_output(['git', '-C', str(resolve_upstream_dir('pokebw2')),
                                                              'show', commit + ':' + rel]))
                elif rel.startswith('port/'):
                    path.write_bytes((ROOT / '3ds_port' / Path(rel).relative_to('port')).read_bytes())
                for name in PATCHES:
                    patch = ROOT / name
                    if f'+++ b/{rel}\n' in patch.read_text():
                        apply_patch(root, patch, include=rel)

            renderer = (root / 'port/nitro/src/port_render2d.c').read_text()
            code = renderer[renderer.index('typedef struct PartRun {'):renderer.index('static int PartSegments(')]
            tables = []
            for rel, names in sources:
                txt = (root / rel).read_text()
                for name in names:
                    m = re.search(r'static const short ' + name + r'\[\]\[8\] = \{.*?\n};', txt, re.S)
                    self.assertIsNotNone(m, f'Missing {name} in {rel}')
                    tables.append(m[0])

            fixture = '''#include <assert.h>
#include <string.h>
#include "port_wide_layout.h"
#define W 256
#define NELEMS(a) (sizeof(a)/sizeof((a)[0]))
typedef struct { int origin, width, nParts; NitroWidePart parts[64]; } Engine;
''' + code + '\n'.join(tables) + r'''
static Engine make_engine(const short (*table)[8], int count) {
    Engine e = {.origin=32, .width=320, .nParts=count};
    for (int i=0; i<count; i++) {
        const short *r = table[i];
        e.parts[i] = (NitroWidePart){.kind=r[0],.bgs=r[1],.top=r[2],.bottom=r[3],.x0=r[4],.x1=r[5],.dx=r[6],.col=r[7]};
    }
    return e;
}
static int source_at(const Engine *e, int bg, int y, int x) {
    PartRun runs[PART_RUNS_MAX];
    int n = PartRuns(e, bg, y, 0, runs), src = -1, found = 0;
    for (int i=0; i<n; i++) {
        if (x >= runs[i].c0 && x < runs[i].c1) {
            found++;
            src = runs[i].col < 0 ? x - e->origin - runs[i].shift : runs[i].col;
        }
    }
    assert(found <= 1);
    return src;
}
int main(void) {
    /* 1. Pokedex Habitat: header docks left and fills plain middle; geographic
     * Unova map (BG2/BG3) stays strictly centered with NO margin fill/tiling. */
    {
        Engine e = make_engine(sPokedexHabitatWideSub, NELEMS(sPokedexHabitatWideSub));
        for (int x=0; x<8; x++) assert(source_at(&e, 1, 10, x) == x);
        for (int x=8; x<72; x++) assert(source_at(&e, 1, 10, x) == 128);
        for (int x=8; x<256; x++) assert(source_at(&e, 1, 10, x+64) == x);
        for (int x=0; x<256; x++) assert(source_at(&e, 0, 10, x) == x);
        for (int bg=2; bg<=3; bg++) {
            for (int x=0; x<32; x++) assert(source_at(&e, bg, 100, x) == -1);
            for (int x=0; x<256; x++) assert(source_at(&e, bg, 100, x+32) == x);
            for (int x=288; x<320; x++) assert(source_at(&e, bg, 100, x) == -1);
        }
    }
    /* 2. Town Map: curved dome BG1 expands across x=128; info text BG0 stays centered. */
    {
        Engine e = make_engine(sTownMapWideSub, NELEMS(sTownMapWideSub));
        for (int x=0; x<128; x++) assert(source_at(&e, 1, 100, x) == x);
        for (int x=128; x<192; x++) assert(source_at(&e, 1, 100, x) == 128);
        for (int x=128; x<256; x++) assert(source_at(&e, 1, 100, x+64) == x);
        for (int x=0; x<256; x++) assert(source_at(&e, 0, 140, x+32) == x);
    }
    /* 3. Medal Box: scrolling 512-row bezel/interior widen at x=128; header title
     * docks left, medal number docks right, body text stays centered. */
    {
        Engine e = make_engine(sMedalBoxWideSub, NELEMS(sMedalBoxWideSub));
        for (int y=16; y<400; y+=120) {
            for (int x=0; x<128; x++) assert(source_at(&e, 0, y, x) == x);
            for (int x=128; x<192; x++) assert(source_at(&e, 0, y, x) == 128);
            for (int x=128; x<256; x++) assert(source_at(&e, 0, y, x+64) == x);
        }
        for (int x=0; x<192; x++) assert(source_at(&e, 3, 12, x) == x);
        for (int x=192; x<256; x++) assert(source_at(&e, 3, 12, x+64) == x);
        for (int x=0; x<256; x++) assert(source_at(&e, 3, 128, x+32) == x);
    }
    /* 4. Move Tutor: left move slots and right Pokemon card split at x=155. */
    {
        Engine e = make_engine(sMoveTutorWideMain, NELEMS(sMoveTutorWideMain));
        for (int x=0; x<155; x++) assert(source_at(&e, 3, 80, x) == x);
        for (int x=155; x<219; x++) assert(source_at(&e, 3, 80, x) == 155);
        for (int x=155; x<256; x++) assert(source_at(&e, 3, 80, x+64) == x);
        for (int x=0; x<155; x++) assert(source_at(&e, 2, 80, x) == x);
        for (int x=155; x<256; x++) assert(source_at(&e, 2, 80, x+64) == x);
    }
    /* 5. Hall of Fame PC: crimson margins fill from col 0/255; ornate gold card centered. */
    {
        Engine e = make_engine(sHallOfFamePCWideSub, NELEMS(sHallOfFamePCWideSub));
        for (int x=0; x<32; x++) assert(source_at(&e, 0, 100, x) == 0);
        for (int x=0; x<256; x++) assert(source_at(&e, 0, 100, x+32) == x);
        for (int x=288; x<320; x++) assert(source_at(&e, 0, 100, x) == 255);
    }
    /* 6. Mailbox: centered envelope card + 8px grid copied from x=248..255 on both sides. */
    {
        Engine e = make_engine(sMailBoxWideSub, NELEMS(sMailBoxWideSub));
        for (int x=0; x<32; x++) assert(source_at(&e, 3, 100, x) == 248 + (x & 7));
        for (int x=0; x<256; x++) assert(source_at(&e, 3, 100, x+32) == x);
        for (int x=288; x<320; x++) assert(source_at(&e, 3, 100, x) == 248 + (x & 7));
    }
    /* 7. Key System: top header tab/text dock left with brown bar filling middle;
     * vignette grid splits at x=128 with 8px center strip copied across 128..192. */
    {
        Engine e = make_engine(sKeySystemWideMain, NELEMS(sKeySystemWideMain));
        for (int x=0; x<256; x++) assert(source_at(&e, 0, 12, x) == x);
        for (int x=0; x<120; x++) assert(source_at(&e, 2, 12, x) == x);
        for (int x=120; x<184; x++) assert(source_at(&e, 2, 12, x) == 200);
        for (int x=120; x<256; x++) assert(source_at(&e, 2, 12, x+64) == x);
        for (int x=0; x<128; x++) assert(source_at(&e, 3, 100, x) == x);
        for (int x=128; x<192; x++) assert(source_at(&e, 3, 100, x) == 120 + (x & 7));
        for (int x=128; x<256; x++) assert(source_at(&e, 3, 100, x+64) == x);
    }
    /* 8. SHOW-backed apps: periodic backdrop spans full canvas (-32..287) while
     * text/card layers stay strictly centered. */
    {
        Engine e = make_engine(sMedalInfoViewerWideSub, NELEMS(sMedalInfoViewerWideSub));
        for (int x=0; x<320; x++) assert(source_at(&e, 0, 100, x) == x - 32);
    }
    {
        Engine e = make_engine(sNameInputWideSub, NELEMS(sNameInputWideSub));
        for (int x=0; x<320; x++) assert(source_at(&e, 1, 100, x) == x - 32);
        for (int x=0; x<256; x++) assert(source_at(&e, 0, 100, x+32) == x);
    }
    {
        Engine e = make_engine(sCodeInputWideSub, NELEMS(sCodeInputWideSub));
        for (int x=0; x<320; x++) assert(source_at(&e, 1, 100, x) == x - 32);
        for (int x=0; x<256; x++) assert(source_at(&e, 0, 100, x+32) == x);
    }
    {
        Engine e = make_engine(sMailViewWideSub, NELEMS(sMailViewWideSub));
        for (int x=0; x<320; x++) assert(source_at(&e, 0, 100, x) == x - 32);
    }
    {
        Engine e = make_engine(sEasyChatSelectWideSub, NELEMS(sEasyChatSelectWideSub));
        for (int x=0; x<320; x++) assert(source_at(&e, 0, 100, x) == x - 32);
        for (int x=0; x<256; x++) assert(source_at(&e, 1, 60, x+32) == x);
    }
    {
        Engine e = make_engine(sEasyChatInputWideSub, NELEMS(sEasyChatInputWideSub));
        for (int x=0; x<320; x++) assert(source_at(&e, 1, 100, x) == x - 32);
        for (int x=0; x<256; x++) assert(source_at(&e, 3, 60, x+32) == x);
    }
    {
        Engine e = make_engine(sTrialHouseAwardWideMain, NELEMS(sTrialHouseAwardWideMain));
        for (int x=0; x<320; x++) assert(source_at(&e, 1, 100, x) == x - 32);
        for (int x=0; x<256; x++) assert(source_at(&e, 2, 100, x+32) == x);
    }
    {
        Engine e = make_engine(sMysteryGiftWideMain, NELEMS(sMysteryGiftWideMain));
        for (int x=0; x<32; x++) assert(source_at(&e, 2, 80, x) == 0);
        for (int x=0; x<256; x++) assert(source_at(&e, 2, 80, x+32) == x);
        for (int x=288; x<320; x++) assert(source_at(&e, 2, 80, x) == 255);
        for (int x=0; x<32; x++) assert(source_at(&e, 3, 100, x) == (x & 7));
        for (int x=0; x<256; x++) assert(source_at(&e, 3, 100, x+32) == x);
        for (int x=288; x<320; x++) assert(source_at(&e, 3, 100, x) == 248 + (x & 7));
        for (int x=0; x<256; x++) assert(source_at(&e, 1, 100, x+32) == x);
    }
    /* 9. Summary Move Detail: vertical divider at x=136..143 and bullet dots at
     * x=72..79 appear strictly once across the entire 320px canvas. */
    {
        Engine e = make_engine(sStatusWideMoveUpper, NELEMS(sStatusWideMoveUpper));
        int divider_hits = 0, dot_hits = 0;
        for (int x=0; x<320; x++) {
            int s = source_at(&e, 2, 64, x);
            assert(s >= 0 && s < 256);
            if (s == 140) divider_hits++;
            if (s == 76) dot_hits++;
        }
        assert(divider_hits == 1);
        assert(dot_hits == 1);
    }
    /* 10. Summary Ribbon List: bottom-left bevel (0..63) and top-right bevel
     * (144..255) stay intact and appear strictly once. */
    {
        Engine e = make_engine(sStatusWideRibbonListUpper, NELEMS(sStatusWideRibbonListUpper));
        for (int x=0; x<64; x++) assert(source_at(&e, 2, 168, x) == x);
        for (int x=64; x<96; x++) assert(source_at(&e, 2, 168, x) == x);
        for (int x=96; x<176; x++) assert(source_at(&e, 2, 168, x) == x - 32);
        for (int x=176; x<208; x++) assert(source_at(&e, 2, 168, x) == x - 64);
        for (int x=208; x<320; x++) assert(source_at(&e, 2, 168, x) == x - 64);
    }
    /* 11. Summary Ribbon Detail: bullet dot (32..39) appears strictly once. */
    {
        Engine e = make_engine(sStatusWideRibbonDetailUpper, NELEMS(sStatusWideRibbonDetailUpper));
        int dot_hits = 0;
        for (int x=0; x<320; x++) {
            int s = source_at(&e, 2, 64, x);
            assert(s >= 0 && s < 256);
            if (s == 36) dot_hits++;
        }
        assert(dot_hits == 1);
    }
    /* 12. Starter Choice: BG1 uniform dark band spans 320px; BG2 text centered. */
    {
        Engine e = make_engine(sPokemonSelectWideMain, NELEMS(sPokemonSelectWideMain));
        for (int x=0; x<320; x++) assert(source_at(&e, 1, 150, x) == x - 32);
        for (int x=0; x<256; x++) assert(source_at(&e, 2, 150, x+32) == x);
    }
    /* 13. Battle Recorder: symmetric vignette bevels dock outward; pure interior fills middle. */
    {
        Engine e = make_engine(sBattleRecorderWideMain, NELEMS(sBattleRecorderWideMain));
        for (int x=0; x<128; x++) assert(source_at(&e, 3, 80, x) == x);
        for (int x=128; x<192; x++) assert(source_at(&e, 3, 80, x) == x - 80);
        for (int x=192; x<320; x++) assert(source_at(&e, 3, 80, x) == x - 64);
        for (int x=0; x<256; x++) assert(source_at(&e, 1, 80, x+32) == x);
    }
    /* 14. Marine Tube Board: dark-navy outer wall extends; framed illustration stays centered. */
    {
        Engine e = make_engine(sMarineTubeBoardWideMain, NELEMS(sMarineTubeBoardWideMain));
        for (int x=0; x<32; x++) assert(source_at(&e, 1, 100, x) == 0);
        for (int x=0; x<256; x++) assert(source_at(&e, 1, 100, x+32) == x);
        for (int x=288; x<320; x++) assert(source_at(&e, 1, 100, x) == 255);
    }
    /* 15. Battle Upper: BG2 (player ability) docks left (-32); BG3 (foe ability
     * and level-up stat box across 0..512) docks right (+32); BG1 wide dialogue
     * stays outside partBgs. */
    {
        Engine e = make_engine(sBattleUpperWideMain, NELEMS(sBattleUpperWideMain));
        for (int x=0; x<256; x++) assert(source_at(&e, 2, 100, x) == x);
        for (int x=0; x<256; x++) assert(source_at(&e, 3, 100, x+64) == x);
        for (int x=0; x<256; x++) assert(source_at(&e, 3, 320, x+64) == x);
        assert(source_at(&e, 1, 160, 100) == -1);
    }
    /* 16. Evolution & Egg demos: BG2 cinematic bars span 320px; BG1 wide dialogue outside partBgs. */
    {
        Engine e1 = make_engine(sEvolutionDemoWideMain, NELEMS(sEvolutionDemoWideMain));
        Engine e2 = make_engine(sEggDemoWideMain, NELEMS(sEggDemoWideMain));
        for (int x=0; x<320; x++) {
            assert(source_at(&e1, 2, 8, x) == x - 32);
            assert(source_at(&e2, 2, 184, x) == x - 32);
        }
        assert(source_at(&e1, 1, 160, 100) == -1);
        assert(source_at(&e2, 1, 160, 100) == -1);
    }
    /* 17. Musical Dressing Room: 4-scallop valance (rows 0..32) + wide curtains + sliding BGs. */
    {
        Engine e = make_engine(sDressUpFittingWideSub, NELEMS(sDressUpFittingWideSub));
        for (int x=0; x<8; x++) assert(source_at(&e, 0, 16, x) == 10);
        for (int x=8; x<160; x++) assert(source_at(&e, 0, 16, x) == x - 8);
        for (int x=160; x<208; x++) assert(source_at(&e, 0, 16, x) == x - 56);
        for (int x=208; x<312; x++) assert(source_at(&e, 0, 16, x) == x - 56);
        for (int x=312; x<320; x++) assert(source_at(&e, 0, 16, x) == 245);
        for (int x=0; x<8; x++) assert(source_at(&e, 0, 180, x) == 0);
        for (int x=312; x<320; x++) assert(source_at(&e, 0, 180, x) == 255);
        for (int x=0; x<320; x++) assert(source_at(&e, 3, 100, x) == x - 32);
    }
    /* 18. PWT List & Win Record: periodic wave-diamond backdrops span 320px; bracket/card centered. */
    {
        Engine e1 = make_engine(sWorldTournamentListWideMain, NELEMS(sWorldTournamentListWideMain));
        Engine e2 = make_engine(sWinRecordWideSub, NELEMS(sWinRecordWideSub));
        for (int x=0; x<320; x++) {
            assert(source_at(&e1, 3, 80, x) == x - 32);
            assert(source_at(&e2, 3, 80, x) == x - 32);
        }
        for (int x=0; x<256; x++) {
            assert(source_at(&e1, 2, 80, x+32) == x);
            assert(source_at(&e2, 2, 80, x+32) == x);
        }
    }
    /* 19. Battle Subway Records: uniform interior fills 64px gap; left tab & BG0 text dock left. */
    {
        Engine e = make_engine(sBSubwayRecordsWideSub, NELEMS(sBSubwayRecordsWideSub));
        for (int x=0; x<120; x++) assert(source_at(&e, 1, 64, x) == x);
        for (int x=120; x<184; x++) assert(source_at(&e, 1, 64, x) == x - 8);
        for (int x=184; x<320; x++) assert(source_at(&e, 1, 64, x) == x - 64);
        for (int x=0; x<256; x++) assert(source_at(&e, 0, 64, x) == x);
    }
    /* 20. Pokestar Movie Select & Record Monitor: uniform surrounds fill margins; posters/cards centered. */
    {
        Engine e1 = make_engine(sPokestarSelectScreenWideSub, NELEMS(sPokestarSelectScreenWideSub));
        Engine e2 = make_engine(sPokestarRecordMonitorWideMain, NELEMS(sPokestarRecordMonitorWideMain));
        for (int x=0; x<32; x++) {
            assert(source_at(&e1, 1, 80, x) == 0);
            assert(source_at(&e2, 1, 80, x) == 0);
        }
        for (int x=0; x<256; x++) {
            assert(source_at(&e1, 1, 80, x+32) == x);
            assert(source_at(&e1, 2, 80, x+32) == x);
            assert(source_at(&e2, 1, 80, x+32) == x);
        }
        for (int x=288; x<320; x++) {
            assert(source_at(&e1, 1, 80, x) == 255);
            assert(source_at(&e2, 2, 80, x) == 255);
        }
        for (int x=0; x<320; x++) assert(source_at(&e2, 3, 176, x) == x - 32);
    }
    /* 21. Musical Stage, Pokestar Count, Monolith, Unity Tower: wide backdrops/curtains; centered UI. */
    {
        Engine e1 = make_engine(sMusicalStageActingWideMain, NELEMS(sMusicalStageActingWideMain));
        Engine e2 = make_engine(sPokestarCountWideMain, NELEMS(sPokestarCountWideMain));
        Engine e3 = make_engine(sMonolithWideMain, NELEMS(sMonolithWideMain));
        Engine e4 = make_engine(sUnityTowerFloorSelectWideSub, NELEMS(sUnityTowerFloorSelectWideSub));
        for (int x=0; x<320; x++) {
            assert(source_at(&e1, 2, 300, x) == x - 32);
            assert(source_at(&e1, 3, 100, x) == x - 32);
            assert(source_at(&e2, 2, 300, x) == x - 32);
            assert(source_at(&e3, 3, 100, x) == x - 32);
        }
        for (int x=0; x<32; x++) {
            assert(source_at(&e2, 1, 8, x) == 0);
            assert(source_at(&e2, 3, 100, x) == 0);
            assert(source_at(&e4, 3, 100, x) == 0);
        }
        for (int x=0; x<256; x++) {
            assert(source_at(&e1, 1, 160, x+32) == x);
            assert(source_at(&e2, 0, 160, x+32) == x);
            assert(source_at(&e2, 1, 8, x+32) == x);
            assert(source_at(&e2, 3, 100, x+32) == x);
            assert(source_at(&e3, 1, 100, x+32) == x);
            assert(source_at(&e4, 0, 16, x+32) == x);
            assert(source_at(&e4, 3, 100, x+32) == x);
        }
        for (int x=288; x<320; x++) {
            assert(source_at(&e2, 1, 8, x) == 255);
            assert(source_at(&e2, 3, 100, x) == 255);
            assert(source_at(&e4, 3, 100, x) == 255);
        }
    }
    /* 22. Pal Pad, The End, Pokestar Book: symmetric cover/book bevels and uniform field margins. */
    {
        Engine e1 = make_engine(sWifiNoteWideSub, NELEMS(sWifiNoteWideSub));
        Engine e2 = make_engine(sTheEndWideMain, NELEMS(sTheEndWideMain));
        Engine e3 = make_engine(sPokestarBookWideMain, NELEMS(sPokestarBookWideMain));
        for (int x=0; x<128; x++) {
            assert(source_at(&e1, 0, 80, x) == x);
            assert(source_at(&e3, 3, 300, x) == x);
        }
        for (int x=128; x<192; x++) {
            assert(source_at(&e1, 0, 80, x) == x - 64);
            assert(source_at(&e3, 3, 300, x) == x - 64);
        }
        for (int x=192; x<320; x++) {
            assert(source_at(&e1, 0, 80, x) == x - 64);
            assert(source_at(&e3, 3, 300, x) == x - 64);
        }
        for (int x=0; x<32; x++) assert(source_at(&e2, 1, 96, x) == 0);
        for (int x=0; x<256; x++) assert(source_at(&e2, 1, 96, x+32) == x);
        for (int x=288; x<320; x++) assert(source_at(&e2, 1, 96, x) == 255);
    }
    /* 23. Season Banner, Boot Logos/Copyright, Ending Staff Roll: symmetric
     * outer-column fills on BG3/BG1 and strictly centered BG0 journey pictures. */
    {
        Engine e1 = make_engine(sSeasonBannerWideMain, NELEMS(sSeasonBannerWideMain));
        Engine e2 = make_engine(sTitleBootScreensWideMain, NELEMS(sTitleBootScreensWideMain));
        Engine e3 = make_engine(sStaffRollWideMain, NELEMS(sStaffRollWideMain));
        for (int x=0; x<32; x++) {
            assert(source_at(&e1, 3, 96, x) == 0);
            assert(source_at(&e2, 1, 96, x) == 0);
            assert(source_at(&e3, 0, 96, x) == -1);
        }
        for (int x=0; x<256; x++) {
            assert(source_at(&e1, 3, 96, x+32) == x);
            assert(source_at(&e2, 1, 96, x+32) == x);
            assert(source_at(&e3, 0, 96, x+32) == x);
        }
        for (int x=288; x<320; x++) {
            assert(source_at(&e1, 3, 96, x) == 255);
            assert(source_at(&e2, 1, 96, x) == 255);
            assert(source_at(&e3, 0, 96, x) == -1);
        }
        assert(source_at(&e3, 1, 96, 160) == -1);
    }
    /* 24. Musical Finale Photo, Pokestar Briefing/Credits, Geonet, Mic Test,
     * Battle Video Save Select, PWT Downloaded Tournaments. */
    {
        Engine e1 = make_engine(sMusicalShotPhotoWideMain, NELEMS(sMusicalShotPhotoWideMain));
        Engine e2 = make_engine(sPokestarBriefingWideMain, NELEMS(sPokestarBriefingWideMain));
        Engine e3 = make_engine(sGeonetWideSub, NELEMS(sGeonetWideSub));
        Engine e4 = make_engine(sMicrophoneTestWideMain, NELEMS(sMicrophoneTestWideMain));
        Engine e5 = make_engine(sBattleRecordSelectWideMain, NELEMS(sBattleRecordSelectWideMain));
        Engine e6 = make_engine(sWorldTournamentDownloadWideSub, NELEMS(sWorldTournamentDownloadWideSub));

        for (int x=0; x<320; x++) {
            assert(source_at(&e1, 2, 300, x) == x - 32);
            assert(source_at(&e1, 3, 100, x) == x - 32);
            assert(source_at(&e6, 3, 100, x) == x - 32);
        }
        for (int x=0; x<256; x++) {
            assert(source_at(&e1, 1, 160, x+32) == x);
            assert(source_at(&e3, 2, 100, x+32) == x);
            assert(source_at(&e4, 0, 12, x) == x);
            assert(source_at(&e4, 2, 100, x+32) == x);
            assert(source_at(&e5, 1, 100, x+32) == x);
            assert(source_at(&e5, 2, 100, x+32) == x);
            assert(source_at(&e5, 3, 100, x+32) == x);
            assert(source_at(&e6, 0, 100, x+32) == x);
            assert(source_at(&e6, 1, 100, x+32) == x);
            assert(source_at(&e6, 2, 100, x+32) == x);
        }
        for (int bg=1; bg<=2; bg++) {
            for (int x=0; x<32; x++) assert(source_at(&e2, bg, 300, x) == 0);
            for (int x=0; x<256; x++) assert(source_at(&e2, bg, 300, x+32) == x);
            for (int x=288; x<320; x++) assert(source_at(&e2, bg, 300, x) == 255);
        }
        for (int x=0; x<32; x++) {
            assert(source_at(&e2, 3, 100, x) == 0);
            assert(source_at(&e5, 2, 100, x) == 0);
        }
        for (int x=0; x<256; x++) assert(source_at(&e2, 3, 100, x+32) == x);
        for (int x=288; x<320; x++) {
            assert(source_at(&e2, 3, 100, x) == 255);
            assert(source_at(&e5, 2, 100, x) == 255);
        }
        for (int x=0; x<128; x++) assert(source_at(&e3, 3, 100, x) == x);
        for (int x=128; x<192; x++) assert(source_at(&e3, 3, 100, x) == x - 64);
        for (int x=192; x<320; x++) assert(source_at(&e3, 3, 100, x) == x - 64);
        for (int x=0; x<80; x++) assert(source_at(&e4, 1, 16, x) == x);
        for (int x=80; x<144; x++) assert(source_at(&e4, 1, 16, x) == x);
        for (int x=144; x<320; x++) assert(source_at(&e4, 1, 16, x) == x - 64);
        for (int x=0; x<16; x++) assert(source_at(&e4, 1, 100, x) == x);
        for (int x=16; x<48; x++) assert(source_at(&e4, 1, 100, x) == x - 8);
        for (int x=48; x<272; x++) assert(source_at(&e4, 1, 100, x) == x - 32);
        for (int x=272; x<304; x++) assert(source_at(&e4, 1, 100, x) == x - 64);
        for (int x=304; x<320; x++) assert(source_at(&e4, 1, 100, x) == x - 64);
    }
    /* 25. Comm/Wi-Fi/IR suite: PDWACC backdrops, GTS/Trade/Spin/Drawing/Multiboot/Camera, and IR screens. */
    {
        Engine pdw[4] = {
            make_engine(sWorldTournamentDownloadNetWideMain, NELEMS(sWorldTournamentDownloadNetWideMain)),
            make_engine(sWifiBSubwayWideMain, NELEMS(sWifiBSubwayWideMain)),
            make_engine(sPdwAccDisplayWideMain, NELEMS(sPdwAccDisplayWideMain)),
            make_engine(sWifiLoginPdwAccWideMain, NELEMS(sWifiLoginPdwAccWideMain)),
        };
        for (int i=0; i<4; i++) {
            for (int x=0; x<320; x++) assert(source_at(&pdw[i], 0, 80, x) == x - 32);
            for (int x=0; x<256; x++) {
                assert(source_at(&pdw[i], 1, 80, x+32) == x);
                assert(source_at(&pdw[i], 2, 80, x+32) == x);
                assert(source_at(&pdw[i], 3, 80, x) == x);
            }
            for (int x=256; x<320; x++) assert(source_at(&pdw[i], 3, 80, x) == 255);
        }

        Engine eGts = make_engine(sWorldTradeTitleWideSub, NELEMS(sWorldTradeTitleWideSub));
        Engine eTrade = make_engine(sPokemonTradeWideMain, NELEMS(sPokemonTradeWideMain));
        Engine eSpin = make_engine(sSpinTradeMainWideMain, NELEMS(sSpinTradeMainWideMain));
        Engine eRec = make_engine(sSpinTradeReceiptWideMain, NELEMS(sSpinTradeReceiptWideMain));
        /* Local calls redraw for every noise scroll. Keep both affine layers
         * out of PartRuns so the renderer can decode whole tiles. */
        Engine call = make_engine(sLocalXtransceiverWideMain, NELEMS(sLocalXtransceiverWideMain));
        for (int i=0; i<call.nParts; i++)
            assert(!(call.parts[i].bgs & (WIDE_BG(2) | WIDE_BG(3))));
        for (int x=0; x<320; x++)
            assert(source_at(&call, 1, 80, x) == x-32);
        Engine eCam = make_engine(sXtransceiverCommGameCameraWideMain, NELEMS(sXtransceiverCommGameCameraWideMain));
        Engine eIrcMenu = make_engine(sIrcBattleMenuWideMain, NELEMS(sIrcBattleMenuWideMain));
        Engine eIrcMatch = make_engine(sIrcBattleMatchWideMain, NELEMS(sIrcBattleMatchWideMain));
        for (int x=0; x<32; x++) {
            assert(source_at(&eGts, 1, 80, x) == 0);
            assert(source_at(&eTrade, 2, 80, x) == 0);
            assert(source_at(&eSpin, 3, 80, x) == 0);
            assert(source_at(&eRec, 1, 80, x) == 0);
            assert(source_at(&eCam, 0, 80, x) == 0);
            assert(source_at(&eIrcMenu, 0, 80, x) == 0);
            assert(source_at(&eIrcMenu, 0, 300, x) == 0);
            assert(source_at(&eIrcMatch, 0, 80, x) == 0);
            assert(source_at(&eIrcMatch, 1, 80, x) == 0);
        }
        for (int x=0; x<256; x++) {
            assert(source_at(&eGts, 1, 80, x+32) == x);
            assert(source_at(&eTrade, 2, 80, x+32) == x);
            assert(source_at(&eSpin, 3, 80, x+32) == x);
            assert(source_at(&eRec, 1, 80, x+32) == x);
            assert(source_at(&eCam, 0, 80, x+32) == x);
            assert(source_at(&eIrcMenu, 0, 300, x+32) == x);
            assert(source_at(&eIrcMenu, 1, 80, x+32) == x);
            assert(source_at(&eIrcMatch, 0, 80, x+32) == x);
            assert(source_at(&eIrcMatch, 1, 80, x+32) == x);
        }
        for (int x=288; x<320; x++) {
            assert(source_at(&eGts, 1, 80, x) == 255);
            assert(source_at(&eTrade, 2, 80, x) == 255);
            assert(source_at(&eSpin, 3, 80, x) == 255);
            assert(source_at(&eRec, 1, 80, x) == 255);
            assert(source_at(&eCam, 0, 80, x) == 255);
            assert(source_at(&eIrcMenu, 0, 300, x) == 255);
            assert(source_at(&eIrcMatch, 0, 80, x) == 255);
            assert(source_at(&eIrcMatch, 1, 80, x) == 255);
        }

        Engine eDraw = make_engine(sDrawingWideSub, NELEMS(sDrawingWideSub));
        Engine eMbData = make_engine(sMultibootDataConvertWideMain, NELEMS(sMultibootDataConvertWideMain));
        Engine eMbMyst = make_engine(sMultibootMysteryWideMain, NELEMS(sMultibootMysteryWideMain));
        for (int x=0; x<32; x++) {
            assert(source_at(&eDraw, 1, 80, x) == 240 + (x % 16));
            assert(source_at(&eMbMyst, 3, 80, x) == (x % 8));
        }
        for (int x=0; x<256; x++) {
            assert(source_at(&eDraw, 0, 80, x+32) == x);
            assert(source_at(&eDraw, 1, 80, x+32) == x);
            assert(source_at(&eMbMyst, 3, 80, x+32) == x);
        }
        for (int x=288; x<320; x++) {
            assert(source_at(&eDraw, 1, 80, x) == 240 + ((x - 288) % 16));
            assert(source_at(&eMbMyst, 3, 80, x) == 248 + ((x - 288) % 8));
        }
        for (int x=0; x<320; x++) assert(source_at(&eMbData, 3, 80, x) == x - 32);

        Engine feel[4] = {
            make_engine(sIrcCompatibilityMenuWideSub, NELEMS(sIrcCompatibilityMenuWideSub)),
            make_engine(sIrcCompatibilityResultWideSub, NELEMS(sIrcCompatibilityResultWideSub)),
            make_engine(sIrcRhythmCheckWideSub, NELEMS(sIrcRhythmCheckWideSub)),
            make_engine(sIrcSyncCheckWideSub, NELEMS(sIrcSyncCheckWideSub)),
        };
        Engine eRank = make_engine(sIrcRankingWideMain, NELEMS(sIrcRankingWideMain));
        for (int x=0; x<32; x++) {
            for (int i=0; i<4; i++) assert(source_at(&feel[i], 2, 80, x) == (x % 16));
            assert(source_at(&eRank, 3, 80, x) == (x % 16));
        }
        for (int x=0; x<256; x++) {
            for (int i=0; i<4; i++) assert(source_at(&feel[i], 2, 80, x+32) == x);
            assert(source_at(&eRank, 3, 80, x+32) == x);
        }
        for (int x=288; x<320; x++) {
            for (int i=0; i<4; i++) assert(source_at(&feel[i], 2, 80, x) == 240 + ((x - 288) % 16));
            assert(source_at(&eRank, 3, 80, x) == 240 + ((x - 288) % 16));
        }
    }
    return 0;
}
'''
            path = root / 'fixture.c'
            path.write_text(fixture)
            binary = root / 'fixture'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror', '-DSDK_PORT_3DS',
                            '-I' + str(root / 'include'), '-I' + str(root / 'port/nitro/include'),
                            str(path), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True, timeout=5)
