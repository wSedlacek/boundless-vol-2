import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]

import replay_harness as rh  # noqa: E402
import run_azahar_test  # noqa: E402
import save_image  # noqa: E402


class ReplayHarnessTests(unittest.TestCase):
    def test_only_automated_t3_launches_pass_an_owner_to_launch_services(self):
        with (
            mock.patch.dict(os.environ, {}, clear=True),
            mock.patch.object(run_azahar_test, '_ensure_cleanup_handlers'),
            mock.patch.object(run_azahar_test, 'ensure_launch_guard_binary', return_value='guard'),
            mock.patch.object(subprocess, 'Popen', side_effect=OSError('fixture')) as launch,
        ):
            def marker(mode):
                with self.assertRaisesRegex(OSError, 'fixture'):
                    run_azahar_test.launch_azahar('/shared/debug.cxi', window_mode=mode)
                env = launch.call_args.kwargs['env']
                return json.loads(env['POKEBW_AZAHAR_ENV_JSON']).get('BOUNDLESS_AZAHAR_OWNER')

            self.assertIsNone(marker('hidden'))
            os.environ['T3CODE_THREAD_ID'] = 'one'
            self.assertIsNone(marker('visible'))
            expected = run_azahar_test.replay_owner(ROOT, 'one')
            self.assertEqual(marker('hidden'), expected)
            self.assertEqual(marker('background'), expected)
            os.environ['T3CODE_THREAD_ID'] = 'two'
            self.assertNotEqual(marker('hidden'), expected)

    def test_field_pacing_includes_startup_drops(self):
        checks = {'max_upper_drops': 0}
        metrics = {'fatal_lines': [], 'upper_present_dropped_total': 1, 'shadow_pacing': {'dropped': 0}}
        self.assertTrue(rh.evaluate_assertions(checks, '', metrics, []))
        metrics['upper_present_dropped_total'] = 0
        self.assertFalse(rh.evaluate_assertions(checks, '', metrics, []))

    def test_field_pacing_rejects_misses_even_at_clean_p95(self):
        checks = {'max_field_p95_ms': 17.5, 'no_field_misses': True}
        window = {'windows': 6, 'worst_p95_ms': 16.73, 'late_windows': 0, 'dropped': 0}
        self.assertFalse(rh.evaluate_assertions(checks, '', {'fatal_lines': [], 'shadow_pacing': window}, []))
        for key in ('dropped', 'late_windows'):
            metrics = {'fatal_lines': [], 'shadow_pacing': {**window, key: 1}}
            self.assertTrue(rh.evaluate_assertions(checks, '', metrics, []))

    def test_pacing_can_disable_implicit_end_capture(self):
        wait = {'wait': 30}
        self.assertEqual(rh.compile_script_and_shots([wait])[1], 'done\n')
        self.assertFalse(rh.compile_script_and_shots([wait, {'shot_done': False}])[1].strip())

    def test_route19_requires_two_eyes_and_contiguous_frames(self):
        self.assertTrue(rh.route19_stereo({}))
        labels = ['idle', *(f'track_{i:03d}' for i in range(6)), 'moving', 'settled']
        shots = {label: {'game_frame': i, 'right': 'unused'} for i, label in enumerate(labels)}
        shots['track_002']['game_frame'] += 1
        self.assertIn('consecutive', rh.route19_stereo(shots)[0])

    def test_harness_never_uses_osascript_or_screencapture(self):
        src = (ROOT / 'tools/port/replay_harness.py').read_text()
        self.assertNotIn('osascript', src)
        self.assertNotIn('screencapture', src)

    def test_inspect_save_bytes_supports_512k_and_1m_saves(self):
        blank = b'\xff' * rh.SAVE_SIZE_VANILLA
        meta_blank = rh.inspect_save_bytes(blank, zone_map={495: 'ZONE_CASTELIA_SEWERS'})
        self.assertTrue(meta_blank['blank'])
        self.assertEqual(meta_blank['variant_guess'], 'black2-debug')
        self.assertEqual(meta_blank['zone_name'], 'NEW_GAME')

        buf = bytearray(rh.SAVE_SIZE_BOUNDLESS)
        buf[0] = 0x01
        loc = save_image.BLOCKS[28][0] + 0x80
        struct.pack_into('<H', buf, loc, 495)
        struct.pack_into('<iii', buf, loc + 4, int(51.5 * 65536), 0, int(11.5 * 65536))
        buf[rh.SAVE_SIZE_VANILLA + 16] = 0xAB
        meta_1m = rh.inspect_save_bytes(bytes(buf), zone_map={495: 'ZONE_CASTELIA_SEWERS'})
        self.assertFalse(meta_1m['blank'])
        self.assertEqual(meta_1m['variant_guess'], 'boundless-b2-debug')
        self.assertEqual(meta_1m['zone_id'], 495)
        self.assertEqual(meta_1m['zone_name'], 'ZONE_CASTELIA_SEWERS')
        self.assertEqual(meta_1m['pos'], [51.5, 0.0, 11.5])
        self.assertTrue(meta_1m['has_ext_save'])

        with self.assertRaises(ValueError):
            rh.inspect_save_bytes(b'too-small')

    def test_catalog_add_resolve_and_overwrite_guard(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            col = root / 'collection'
            src = root / 'sample.sav'
            buf = bytearray(rh.SAVE_SIZE_BOUNDLESS)
            buf[0] = 0x42
            src.write_bytes(buf)

            entry = rh.add_save_to_collection(
                src,
                'castelia-test',
                tags=['battle', 'boundless'],
                description='Test save',
                collection_dir=col,
            )
            self.assertEqual(entry['id'], 'castelia-test')
            self.assertEqual(entry['variant'], 'boundless-b2-debug')
            self.assertEqual(entry['tags'], ['battle', 'boundless'])

            with self.assertRaisesRegex(ValueError, 'already exists'):
                rh.add_save_to_collection(src, 'castelia-test', collection_dir=col)

            resolved_path, resolved_entry = rh.resolve_save('castelia-test', collection_dir=col)
            self.assertEqual(resolved_path, col / 'castelia-test.sav')
            self.assertEqual(resolved_entry['sha256'], entry['sha256'])

    def test_compile_script_and_shots_with_zl_and_ranges(self):
        steps = [
            {'wait': 100, 'zl': True},
            {'tap': 'A', 'frames': 6, 'gap': 14, 'repeat': 2, 'zl': True},
            {'shot': 'mid'},
            {
                'shot_range': {'step': 10, 'prefix': 'seq'},
                'actions': [{'hold': 'UP', 'frames': 20}],
            },
        ]
        script, shots, labels = rh.compile_script_and_shots(steps)
        self.assertEqual(
            script.splitlines(),
            ['100 ZL', '6 A+ZL', '14 ZL', '6 A+ZL', '14 ZL', '20 UP'],
        )
        self.assertIn('at 140', shots)
        self.assertIn('range 140 160 10', shots)
        self.assertEqual(labels[140], 'mid')
        self.assertEqual(labels[150], 'seq_001')

        adhoc = rh.parse_adhoc_script_keys('wait:60,UP:30,A*2,shot:done_here', zl=True)
        sc2, sh2, lbl2 = rh.compile_script_and_shots(adhoc)
        self.assertIn('30 UP+ZL', sc2)
        self.assertEqual(lbl2[138], 'done_here')

    def test_rgb565_and_decode_shot_raw(self):
        # Pure Red (0xF800), Pure Green (0x07E0), Pure Blue (0x001F), White (0xFFFF)
        raw_px = struct.pack('<4H', 0xF800, 0x07E0, 0x001F, 0xFFFF)
        rgb = rh.rgb565_to_rgb888(raw_px, 2, 2)
        self.assertEqual(list(rgb), [255, 0, 0, 0, 255, 0, 0, 0, 255, 255, 255, 255])

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            shot_file = root / 'shot_000123.raw'
            hdr = struct.pack('<4I', rh.SHOT_MAGIC, 2 | (2 << 16), 2 | (1 << 16), 123)
            bot_px = struct.pack('<2H', 0x001F, 0xF800)
            shot_file.write_bytes(hdr + raw_px + bot_px)
            info = rh.decode_shot_raw(shot_file, root, label='sample')
            self.assertEqual(info['game_frame'], 123)
            self.assertTrue(Path(info['top']).is_file())
            self.assertTrue(Path(info['bottom']).is_file())
            self.assertTrue(Path(info['both']).is_file())
            self.assertNotIn('right', info)
            shot_file.write_bytes(hdr + raw_px + bot_px + b'EYE2' + raw_px[::-1])
            pair = rh.decode_shot_raw(shot_file, root, label='stereo')
            self.assertTrue(Path(pair['right']).is_file())
            self.assertEqual(Path(info['bottom']).read_bytes(), Path(pair['bottom']).read_bytes())
            self.assertNotEqual(Path(pair['top']).read_bytes(), Path(pair['right']).read_bytes())
            shot_file.write_bytes(shot_file.read_bytes()[:-1])
            with self.assertRaises(ValueError):
                rh.decode_shot_raw(shot_file, root)

    def test_preserve_replay_dir_restores_on_error_and_rejects_symlinks(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rep = root / 'replay'
            bak = root / 'bak'
            rep.mkdir()
            (rep / 'save.sav').write_bytes(b'original-save')

            with self.assertRaisesRegex(RuntimeError, 'boom'):
                with rh.preserve_replay_dir(rep, bak):
                    (rep / 'save.sav').write_bytes(b'modified-save')
                    (rep / 'shot_000001.raw').write_bytes(b'temp-shot')
                    raise RuntimeError('boom')

            self.assertEqual((rep / 'save.sav').read_bytes(), b'original-save')
            self.assertFalse((rep / 'shot_000001.raw').exists())

            outside = root / 'outside.sav'
            outside.write_bytes(b'precious')
            (rep / 'save.sav').unlink()
            (rep / 'save.sav').symlink_to(outside)
            with self.assertRaisesRegex(ValueError, 'regular file'):
                with rh.preserve_replay_dir(rep, root / 'bak2'):
                    self.fail('must refuse symlink')

    def test_telemetry_parser_and_assertions(self):
        import json as _json
        sample_otel = '\n'.join([
            _json.dumps({'resourceLogs': [{'scopeLogs': [{'logRecords': [
                {'severityNumber': 9, 'severityText': 'INFO', 'body': {'stringValue': 'overlay ov035 loaded'},
                 'attributes': [{'key': 'bw2.subsystem', 'value': {'stringValue': 'nitro'}}, {'key': 'bw2.frame', 'value': {'intValue': '714'}}]},
                {'severityNumber': 9, 'severityText': 'INFO', 'body': {'stringValue': 'overlay ov147 loaded'},
                 'attributes': [{'key': 'bw2.subsystem', 'value': {'stringValue': 'nitro'}}, {'key': 'bw2.frame', 'value': {'intValue': '1700'}}]},
                {'severityNumber': 9, 'severityText': 'INFO', 'body': {'stringValue': 'the clean wide GPU capture copied for an effect (320x192)'},
                 'attributes': [{'key': 'bw2.subsystem', 'value': {'stringValue': 'capture'}}, {'key': 'bw2.frame', 'value': {'intValue': '1709'}}]},
                {'severityNumber': 9, 'severityText': 'INFO', 'body': {'stringValue': 'overlay ov167 loaded'},
                 'attributes': [{'key': 'bw2.subsystem', 'value': {'stringValue': 'nitro'}}, {'key': 'bw2.frame', 'value': {'intValue': '1922'}}]},
            ]}]}]}),
            _json.dumps({'resourceMetrics': [{'scopeMetrics': [{'metrics': [
                {'name': 'bw2.display.fps', 'gauge': {'dataPoints': [{'asDouble': 59.8}]}},
                {'name': 'bw2.game.fps', 'gauge': {'dataPoints': [{'asDouble': 239.4, 'attributes': [{'key': 'bw2.frame', 'value': {'intValue': '4441'}}]}]}},
                {'name': 'bw2.game.read_wait_ms', 'gauge': {'dataPoints': [{'asDouble': 0.0}]}},
                {'name': 'bw2.audio.underruns', 'sum': {'dataPoints': [{'asInt': '0'}]}},
            ]}]}]}),
        ])
        tel = rh.parse_otel_telemetry(sample_otel)
        self.assertEqual(tel['overlay_counts']['ov167'], 1)
        self.assertEqual(tel['display_fps']['p50'], 59.8)
        self.assertEqual(tel['game_fps']['max'], 239.4)
        self.assertEqual(tel['sound_underruns_total'], 0)

        failures = rh.evaluate_assertions(
            {
                'must_contain': ['the clean wide GPU capture copied'],
                'min_overlays': {'ov167': 1},
                'min_game_fps_max': 200,
                'min_shots': 1,
            },
            sample_otel,
            tel,
            [{'label': 's1'}],
        )
        self.assertEqual(failures, [])

    def test_field_replay_requires_visible_motion_and_rendered_views(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            frames = []
            for i, value in enumerate((0, 60, 120)):
                path = Path(tmp) / f'{i}.png'
                Image.new('L', (400, 240), value).save(path)
                frames.append({'top': str(path), 'game_frame': i})
            assertions = {'field_motion': True, 'shadow_views': True}
            tel = {'fatal_lines': [], 'shadow_timings': {'views': 2}}
            self.assertFalse(rh.evaluate_assertions(assertions, '', tel, frames[1:]))
            self.assertTrue(rh.evaluate_assertions(assertions, '', tel, frames[:2]))
            self.assertTrue(rh.evaluate_assertions(assertions, '', tel, frames[1:2] * 2))
            tel['shadow_timings'] = {'prepares': 2}
            self.assertTrue(rh.evaluate_assertions(assertions, '', tel, frames[1:]))

    def test_scenarios_json_and_test_binary_recognition(self):
        data = rh.load_scenarios()
        self.assertIn('boundless-target-select-info', data['scenarios'])
        self.assertIn('boundless-plasma-dialogue-zl', data['scenarios'])
        self.assertIn('boundless-route19-overworld', data['scenarios'])

        debug_cxi = ROOT / 'build/replays/apps/boundless-b2-debug.cxi'
        self.assertTrue(run_azahar_test.test_binary(debug_cxi))

    def test_scripted_touch_tokens_compile_and_validate(self):
        steps = rh.parse_adhoc_script_keys('X:8,wait:30,T64_52:8,T192_52+ZL:6')
        script, _, _ = rh.compile_script_and_shots(steps)
        self.assertIn('8 X\n', script)
        self.assertIn('8 T64_52\n', script)
        self.assertIn('6 T192_52+ZL\n', script)
        with self.assertRaises(ValueError):
            rh.compile_script_and_shots(rh.parse_adhoc_script_keys('T256_50:8'))
        with self.assertRaises(ValueError):
            rh.compile_script_and_shots(rh.parse_adhoc_script_keys('T100_192:8'))

    def test_window_mode_resolution_and_cli_flags(self):
        self.assertEqual(run_azahar_test.resolve_window_mode(), 'hidden')
        self.assertEqual(run_azahar_test.resolve_window_mode(hidden=True), 'hidden')
        self.assertEqual(run_azahar_test.resolve_window_mode(hidden=False), 'visible')
        self.assertEqual(run_azahar_test.resolve_window_mode(window_mode='background', hidden=True), 'background')
        with self.assertRaises(ValueError):
            run_azahar_test.resolve_window_mode(window_mode='invalid')

        parser = rh.build_parser()
        args_default = parser.parse_args(['run', 'boundless-route19-overworld'])
        self.assertEqual(rh._window_mode_from_args(args_default), 'hidden')
        args_bg = parser.parse_args(['run', 'boundless-route19-overworld', '--background', '--window-scale', '1.5'])
        self.assertEqual(rh._window_mode_from_args(args_bg), 'background')
        self.assertEqual(args_bg.window_scale, 1.5)
        args_vis = parser.parse_args(['adhoc', '--save', 'foo', '--visible'])
        self.assertEqual(rh._window_mode_from_args(args_vis), 'visible')

    def test_3ds_aspect_geometry_and_qt_config_override(self):
        w2, h2, is_int2 = run_azahar_test.compute_3ds_window_dimensions((3008, 1692))
        self.assertEqual((w2, h2, is_int2), (800, 960, True))
        self.assertAlmostEqual(w2 / h2, 400 / 480, places=6)

        w1, h1, is_int1 = run_azahar_test.compute_3ds_window_dimensions((1280, 800))
        self.assertEqual((w1, h1, is_int1), (400, 480, True))

        w15, h15, is_int15 = run_azahar_test.compute_3ds_window_dimensions((1920, 1080), scale=1.5)
        self.assertEqual((w15, h15, is_int15), (600, 720, False))

        geom = run_azahar_test.build_qt_geometry(100, 60, 800, 960, titlebar_h=28, screen_w=3008)
        self.assertEqual(len(geom), 66)
        magic, major, minor = struct.unpack_from('>IHH', geom, 0)
        self.assertEqual((magic, major, minor), (0x01D9D0CB, 3, 0))
        encoded = run_azahar_test.encode_qbytearray(geom)
        self.assertTrue(encoded.startswith('@ByteArray(') and encoded.endswith(')'))
        self.assertNotIn(',', encoded)

        sample_ini = (
            '[Layout]\n'
            'layout_option=2\n'
            'layout_option\\default=false\n\n'
            '[Renderer]\n'
            'use_integer_scaling=true\n\n'
            '[UI]\n'
            'confirmClose=true\n'
            'confirmClose\\default=true\n'
            'fullscreen=true\n'
            'showStatusBar=true\n'
            'UILayout\\geometry=@ByteArray(old)\n'
        )
        modified = run_azahar_test.patch_qt_config_text(
            sample_ini, run_azahar_test.build_azahar_config_updates(window_scale=1.5)
        )
        self.assertIn('confirmClose=false\n', modified)
        self.assertIn('fullscreen=false\n', modified)
        self.assertIn('layout_option=0\n', modified)
        self.assertIn('showStatusBar=false\n', modified)
        self.assertIn('singleWindowMode=true\n', modified)
        self.assertIn('use_integer_scaling=false\n', modified)
        self.assertIn('UILayout\\geometry=@ByteArray(', modified)
        self.assertIn('[Audio]\n', modified)
        self.assertIn('output_type=1\n', modified)
        self.assertIn('output_device=None\n', modified)
        self.assertIn('input_type=1\n', modified)
        self.assertIn('input_device=None\n', modified)
        self.assertIn('audio_emulation=0\n', modified)
        self.assertIn('enable_audio_stretching=false\n', modified)
        self.assertIn('enable_realtime_audio=false\n', modified)
        self.assertIn('volume=0\n', modified)
        self.assertIn('check_for_update_on_start=false\n', modified)
        self.assertIn('enable_discord_presence=false\n', modified)
        self.assertIn('custom_textures=false\n', modified)
        self.assertIn('preload_textures=false\n', modified)
        self.assertIn('disable_right_eye_render=true\n', modified)
        self.assertIn('use_vsync=false\n', modified)
        self.assertIn('render_3d=0\n', modified)

    def test_parallel_azahar_sandboxes_isolate_config_sdmc_and_cleanup(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            host = root / 'host-azahar'
            (host / 'config/custom').mkdir(parents=True)
            (host / 'nand/data').mkdir(parents=True)
            (host / 'sysdata').mkdir(parents=True)
            (host / 'shaders').mkdir(parents=True)
            (host / 'load/textures').mkdir(parents=True)
            profile = host / 'sdmc/3ds/pokebw-3ds/black2-dev'
            (profile / 'replay').mkdir(parents=True)
            (profile / 'fmv').mkdir(parents=True)
            (host / 'sdmc/3ds/dspfirm.cdc').write_bytes(b'dsp-fw')
            (profile / 'black2-nitrofs-1.pak').write_bytes(b'pak-data')
            (profile / 'manifest.json').write_text('{"ok": true}\n')
            (profile / 'nvram.bin').write_bytes(b'nvram')
            (profile / 'save.sav').write_bytes(b'LIVE-USER-SAVE')
            (profile / 'replay/log.txt').write_text('stale host log\n')
            (profile / 'replay/save.sav').write_bytes(b'stale host replay save')
            (host / 'nand/data/cfg').write_bytes(b'nand-cfg')
            (host / 'sysdata/play_time.bin').write_bytes(b'playtime')
            host_custom_ini = (
                '[Audio]\n'
                'audio_emulation=2\n'
                'audio_emulation\\use_global=false\n'
                'enable_audio_stretching=true\n'
                'enable_audio_stretching\\use_global=false\n'
                'enable_realtime_audio=true\n'
                'enable_realtime_audio\\use_global=false\n'
                'volume=1\n'
                'volume\\use_global=false\n\n'
                '[Renderer]\n'
            )
            (host / 'config/custom/000400000B2D5100.ini').write_text(host_custom_ini)

            host_ini = (
                '[Audio]\n'
                'audio_emulation=2\n'
                'audio_emulation\\default=false\n'
                'enable_audio_stretching=true\n'
                'enable_audio_stretching\\default=false\n'
                'enable_realtime_audio=true\n'
                'enable_realtime_audio\\default=false\n'
                'output_type=0\n'
                'output_type\\default=true\n'
                'output_device=Auto\n'
                'input_type=0\n'
                'input_type\\default=true\n'
                'input_device=Auto\n'
                'volume=1\n'
                'volume\\default=true\n\n'
                '[Renderer]\nresolution_factor=5\n'
                '[Layout]\nfilter_mode=true\n'
                '[Data%20Storage]\n'
                f'nand_directory={host}/nand/\n'
                f'sdmc_directory={host}/sdmc/\n'
                'use_custom_storage=true\n\n'
                '[UI]\n'
                'confirmClose=true\n'
                'fullscreen=true\n'
            )
            host_cfg = host / 'config/qt-config.ini'
            host_cfg.write_text(host_ini)

            sandboxes_base = root / 'sandboxes'
            with run_azahar_test.azahar_sandbox(
                base_dir=sandboxes_base,
                host_user_dir=host,
                profile_rel='3ds/pokebw-3ds/black2-dev',
                window_scale=1.5,
            ) as sb1, run_azahar_test.azahar_sandbox(
                base_dir=sandboxes_base,
                host_user_dir=host,
                profile_rel='3ds/pokebw-3ds/black2-dev',
                window_scale=1.0,
            ) as sb2:
                self.assertNotEqual(sb1.root, sb2.root)
                self.assertEqual(sb1.env['XDG_DATA_HOME'], str(sb1.xdg_data_home))
                self.assertEqual(sb1.env['XDG_CONFIG_HOME'], str(sb1.xdg_config_home))
                self.assertEqual(sb1.env['XDG_CACHE_HOME'], str(sb1.xdg_cache_home))
                self.assertEqual(sb1.env['SDL_AUDIODRIVER'], 'dummy')

                # Host qt-config.ini and custom per-game configs are never mutated.
                self.assertEqual(host_cfg.read_text(), host_ini)
                self.assertEqual((host / 'config/custom/000400000B2D5100.ini').read_text(), host_custom_ini)

                # Each sandbox config redirects storage and disables audio/mic backends completely.
                cfg1 = sb1.config_path.read_text()
                cfg2 = sb2.config_path.read_text()
                for cfg in (cfg1, cfg2):
                    self.assertIn('resolution_factor=1\n', cfg)
                    self.assertIn('resolution_factor\\default=false\n', cfg)
                    self.assertIn('filter_mode=false\n', cfg)
                    self.assertIn('filter_mode\\default=false\n', cfg)
                    self.assertIn('output_type=1\n', cfg)
                    self.assertIn('output_type\\default=false\n', cfg)
                    self.assertIn('output_device=None\n', cfg)
                    self.assertIn('input_type=1\n', cfg)
                    self.assertIn('input_type\\default=false\n', cfg)
                    self.assertIn('input_device=None\n', cfg)
                    self.assertIn('audio_emulation=0\n', cfg)
                    self.assertIn('enable_audio_stretching=false\n', cfg)
                    self.assertIn('enable_realtime_audio=false\n', cfg)
                    self.assertIn('volume=0\n', cfg)
                    self.assertIn('check_for_update_on_start=false\n', cfg)
                    self.assertIn('enable_discord_presence=false\n', cfg)
                    self.assertIn('custom_textures=false\n', cfg)
                    self.assertIn('preload_textures=false\n', cfg)
                    self.assertIn('disable_right_eye_render=true\n', cfg)
                    self.assertIn('use_vsync=false\n', cfg)
                    self.assertIn('render_3d=0\n', cfg)
                self.assertFalse((sb1.user_dir / 'load').exists())
                custom1 = (sb1.config_dir / 'custom/000400000B2D5100.ini').read_text()
                self.assertIn('audio_emulation\\use_global=true\n', custom1)
                self.assertIn('enable_audio_stretching\\use_global=true\n', custom1)
                self.assertIn('enable_realtime_audio\\use_global=true\n', custom1)
                self.assertIn('volume\\use_global=true\n', custom1)
                self.assertIn('custom_textures\\use_global=true\n', custom1)
                self.assertIn('resolution_factor\\use_global=true\n', custom1)
                self.assertIn('confirmClose=false\n', cfg1)
                self.assertIn('use_custom_storage=false\n', cfg1)
                self.assertIn(f'sdmc_directory={sb1.sdmc_dir.resolve()}/\n', cfg1)
                self.assertIn(f'sdmc_directory={sb2.sdmc_dir.resolve()}/\n', cfg2)
                self.assertNotIn(str(sb1.sdmc_dir.resolve()), cfg2)

                # Read-only assets exist; live save & stale host replay files are excluded.
                p1 = sb1.profile_dir('3ds/pokebw-3ds/black2-dev')
                p2 = sb2.profile_dir('3ds/pokebw-3ds/black2-dev')
                self.assertEqual((p1 / 'black2-nitrofs-1.pak').read_bytes(), b'pak-data')
                self.assertEqual((sb1.sdmc_dir / '3ds/dspfirm.cdc').read_bytes(), b'dsp-fw')
                self.assertFalse((p1 / 'save.sav').exists())
                self.assertFalse((p1 / 'replay/log.txt').exists())
                self.assertFalse((p1 / 'replay/save.sav').exists())

                # Writes in sandbox 1 never leak into sandbox 2 or host.
                (p1 / 'replay/log.txt').write_text('agent-1\n')
                (p2 / 'replay/log.txt').write_text('agent-2\n')
                (sb1.user_dir / 'sysdata/play_time.bin').write_bytes(b'agent-1-time')
                self.assertEqual((p2 / 'replay/log.txt').read_text(), 'agent-2\n')
                self.assertEqual((profile / 'replay/log.txt').read_text(), 'stale host log\n')
                self.assertEqual((host / 'sysdata/play_time.bin').read_bytes(), b'playtime')

                sb1_root, sb2_root = sb1.root, sb2.root

            # Both sandboxes are cleaned up automatically on context exit.
            self.assertFalse(sb1_root.exists())
            self.assertFalse(sb2_root.exists())
            self.assertEqual((profile / 'save.sav').read_bytes(), b'LIVE-USER-SAVE')

    def test_close_instance_only_terminates_target_pid(self):
        proc_a = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])
        proc_b = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])
        try:
            self.assertTrue(run_azahar_test.pid_alive(proc_a.pid))
            self.assertTrue(run_azahar_test.pid_alive(proc_b.pid))
            run_azahar_test.close_instance(proc_a.pid)
            proc_a.wait(timeout=2)
            self.assertFalse(run_azahar_test.pid_alive(proc_a.pid))
            self.assertTrue(run_azahar_test.pid_alive(proc_b.pid))
        finally:
            for p in (proc_a, proc_b):
                if p.poll() is None:
                    p.kill()
                    p.wait(timeout=2)

    def test_stale_sandbox_reaping_and_unique_out_dir(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            stale = base / 'azahar-sandbox-999999-old'
            stale.mkdir()
            stale_pid = stale / 'owner.pid'
            stale_pid.write_text('999999\n')
            os.utime(stale_pid, (1, 1))

            live = base / f'azahar-sandbox-{os.getpid()}-live'
            live.mkdir()
            live_pid = live / 'owner.pid'
            live_pid.write_text(f'{os.getpid()}\n')
            os.utime(live_pid, (1, 1))

            run_azahar_test._reap_stale_sandboxes(base, min_age_sec=1.0)
            self.assertFalse(stale.exists())
            self.assertTrue(live.exists())

        d1 = rh._allocate_replay_out_dir('parallel-smoke-check')
        d2 = rh._allocate_replay_out_dir('parallel-smoke-check')
        try:
            self.assertNotEqual(d1, d2)
            self.assertTrue(d1.is_dir() and d2.is_dir())
        finally:
            d1.rmdir()
            d2.rmdir()

    def test_test_binary_recognizes_sandboxed_installed_cia(self):
        sandbox_app = (
            ROOT
            / 'build/replays/.sandboxes/azahar-sandbox-1-abc/xdg-data/azahar-emu/sdmc/'
            'Nintendo 3DS/00000000000000000000000000000000/00000000000000000000000000000000/'
            'title/00040000/0b2d5100/content/00000000.app'
        )
        self.assertTrue(run_azahar_test.test_binary(sandbox_app))
        store_cxi = run_azahar_test.global_store_dir('debug-cxi', create=False) / 'boundless-b2-debug-0123456789abcdef.cxi'
        self.assertTrue(run_azahar_test.test_binary(store_cxi))
        self.assertFalse(run_azahar_test.test_binary(Path('/tmp/not-our-binary.3dsx')))

    def test_swift_interpreter_prefers_apple_system_toolchain_on_macos(self):
        self.assertEqual(
            run_azahar_test.swift_interpreter_cmd(
                platform='darwin',
                is_executable=lambda p: p in {'/usr/bin/xcrun', '/usr/bin/swift'},
            ),
            ['/usr/bin/xcrun', '--toolchain', 'default', 'swift'],
        )
        self.assertEqual(
            run_azahar_test.swift_interpreter_cmd(
                platform='darwin',
                is_executable=lambda p: p == '/usr/bin/swift',
            ),
            ['/usr/bin/swift'],
        )
        self.assertEqual(
            run_azahar_test.swift_interpreter_cmd(
                platform='darwin',
                is_executable=lambda _p: False,
            ),
            ['swift'],
        )
        self.assertEqual(
            run_azahar_test.swift_interpreter_cmd(
                platform='linux',
                is_executable=lambda _p: True,
            ),
            ['swift'],
        )
        runner_src = (ROOT / 'tools/port/run_azahar_test.py').read_text()
        self.assertNotIn("['swift', '-e'", runner_src)
        if sys.platform == 'darwin' and os.access('/usr/bin/xcrun', os.X_OK):
            # Verify the launch guard parses and runs under the resolved interpreter
            # even when swiftly precedes /usr/bin on PATH and TOOLCHAINS is overridden.
            env = os.environ.copy()
            env['PATH'] = f"{Path.home() / '.swiftly/bin'}:{env.get('PATH', '')}"
            env['TOOLCHAINS'] = 'org.swift.642202610261a'
            proc = subprocess.run(
                [*run_azahar_test.swift_interpreter_cmd(), '-e', run_azahar_test._SWIFT_LAUNCH_GUARD],
                capture_output=True,
                text=True,
                env=env,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 2, msg=proc.stderr)
            self.assertIn('usage: guard', proc.stderr)
            self.assertIn('kill(pid, SIGKILL)', run_azahar_test._SWIFT_LAUNCH_GUARD)
            self.assertIn('getppid()', run_azahar_test._SWIFT_LAUNCH_GUARD)

    def test_cleanup_on_exit_closes_tracked_pids_and_sandboxes(self):
        with tempfile.TemporaryDirectory() as tmp:
            sb_dir = Path(tmp) / 'sb-test'
            sb_dir.mkdir()
            (sb_dir / 'marker.txt').write_text('x', encoding='utf-8')
            closed: list[int] = []
            run_azahar_test._ACTIVE_PIDS.add(999999)
            run_azahar_test._ACTIVE_SANDBOX_DIRS.add(sb_dir)
            orig_close = run_azahar_test.close_instance
            try:
                def fake_close(pid):
                    run_azahar_test._ACTIVE_PIDS.discard(pid)
                    closed.append(pid)

                run_azahar_test.close_instance = fake_close
                run_azahar_test._cleanup_on_exit()
            finally:
                run_azahar_test.close_instance = orig_close
                run_azahar_test._ACTIVE_PIDS.discard(999999)
                run_azahar_test._ACTIVE_SANDBOX_DIRS.discard(sb_dir)
            self.assertEqual(closed, [999999])
            self.assertFalse(sb_dir.exists())


if __name__ == '__main__':
    unittest.main()
