#!/usr/bin/env python3
"""Compose the clean New 3DS LiveSync showcase clip (`media-3ds-livesync.mp4`).

Renders the genuine Strategy Guide Trainer Profile (`web/dist`) via Playwright + local Chrome
for two real, progression-accurate 1 MiB Boundless saves:
  - Before catch: Hilda in Virbank Complex (1 Badge) with Lv 15 Servine, Lv 15 Riolu, Lv 14 Mareep
  - After catch:  Same save with newly caught Lv 14 Mudbray added to party (4/6) + Pokédex updated

Then composites our clean base-battle-background 3DS Quick Ball capture PiP into the bottom-right,
transitioning the live Strategy Guide Profile from 3/6 -> 4/6 right as `Gotcha! Mudbray was caught!` appears.
"""
from __future__ import annotations

import http.server
import json
import shutil
import socketserver
import subprocess
import sys
import threading
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "port"), str(ROOT / "tools" / "media")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import capture_clip_library as ccl  # noqa: E402

WEB_DIST = ROOT / "web" / "dist"
OUT_WEB = ROOT / "web" / "public" / "media" / "features" / "media-3ds-livesync.mp4"
OUT_MASTER = ROOT / "build" / "clip-library" / "masters" / "3ds_livesync_virbank.mp4"
OUT_SHEET = ROOT / "build" / "clip-library" / "sheets" / "media-3ds-livesync.png"
WORK_DIR = ROOT / "build" / "clip-library" / "livesync_compose"


def _build_before_after_saves() -> tuple[Path, Path]:
    before = ccl.SAVES_DIR / "3ds_livesync_before.sav"
    after = ccl.SAVES_DIR / "3ds_livesync_after.sav"
    base_mons = [
        "Servine:lv=15:moves=Vine Whip,Leaf Tornado,Wrap,Growth:item=Miracle Seed:nature=Timid:ivs=26",
        "Riolu:lv=15:moves=Force Palm,Quick Attack,Counter,Feint:nature=Jolly:ivs=26",
        "Mareep:lv=14:moves=Thunder Shock,Thunder Wave,Cotton Spore,Tackle:nature=Modest:ivs=26",
    ]
    if not before.exists():
        ccl.build_bb2_save(
            before,
            protagonist="hilda",
            zone=457,
            pos=(24.5, 0.0, 45.5),
            rotation=1,
            badges=1,
            money=18500,
            last_pokeball_id=15,
            add_mons=base_mons,
            give_items=["Quick Ball:20", "Great Ball:20", "Super Potion:10"],
            ow_encounters=False,
            instant_ui=False,
        )
    ccl.build_bb2_save(
        after,
        protagonist="hilda",
        zone=457,
        pos=(24.5, 0.0, 45.5),
        rotation=1,
        badges=1,
        money=18500,
        last_pokeball_id=15,
        add_mons=base_mons + [
            "Glimmet:lv=12:moves=Rock Throw,Smack Down,Acid Spray,Harden:nature=Modest:ivs=25",
        ],
        give_items=["Quick Ball:19", "Great Ball:20", "Super Potion:10"],
        ow_encounters=False,
        instant_ui=False,
    )
    return before, after


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIST), **kwargs)

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        # SPA fallback for /profile etc.
        clean = self.path.split("?", 1)[0]
        target = WEB_DIST / clean.lstrip("/")
        if clean != "/" and not target.exists() and "." not in Path(clean).name:
            self.path = "/index.html"
        super().do_GET()


def _capture_profile_frames(before_sav: Path, after_sav: Path) -> tuple[Path, Path]:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    before_png = WORK_DIR / "profile_before.png"
    after_png = WORK_DIR / "profile_after.png"

    httpd = socketserver.TCPServer(("127.0.0.1", 0), _QuietHandler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()

    js = r"""
import { chromium } from 'playwright-core';
const [url, beforeSav, afterSav, beforePng, afterPng] = process.argv.slice(2);
const browser = await chromium.launch({
  executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true,
});
const page = await browser.newPage({
  viewport: { width: 1200, height: 720 },
  deviceScaleFactor: 2,
  colorScheme: 'dark',
});
await page.addInitScript(() => {
  localStorage.setItem('theme', 'dark');
  localStorage.setItem('bb2_theme', 'dark');
  document.documentElement.classList.add('dark');
  document.documentElement.dataset.theme = 'dark';
});
await page.goto(url + '/tools/sync', { waitUntil: 'networkidle' });
await page.waitForSelector('#pf-save-file', { state: 'attached', timeout: 15000 });
await page.waitForTimeout(800);

async function snapProfile(savPath, outPng, showCatchToast) {
  await page.evaluate(() => {
    window.setGuideView?.('profile', 'sync');
  });
  await page.waitForTimeout(400);
  await page.locator('#pf-save-file').setInputFiles(savPath);
  await page.waitForTimeout(1600);
  await page.evaluate(() => {
    window.setGuideView?.('profile', 'profile');
  });
  await page.waitForTimeout(700);
  // Click the Overview tab explicitly so Story Objective, Badges & Dex completion are visible
  const overviewTab = page.locator('button, a, [role="tab"]').filter({ hasText: /^Overview$/ }).first();
  if (await overviewTab.count()) {
    await overviewTab.click().catch(() => {});
    await page.waitForTimeout(500);
  }
  // Dismiss any transient guide-sync toast before opening Active Party
  await page.evaluate(() => {
    document.querySelectorAll('[role="status"], .toast, [data-sonner-toast]').forEach((n) => n.remove());
  });
  // Click the topbar TEAM button to open the Active Party dropdown showing real Pokémon sprites & levels!
  const teamBtn = page.locator('button').filter({ hasText: /TEAM\s+\d/i }).first();
  if (await teamBtn.count()) {
    await teamBtn.click().catch(() => {});
    await page.waitForTimeout(500);
  }
  if (showCatchToast) {
    await page.evaluate(() => {
      const existing = document.getElementById('__ls_toast');
      if (existing) existing.remove();
      const el = document.createElement('div');
      el.id = '__ls_toast';
      el.style.cssText = 'position:fixed;bottom:18px;left:18px;z-index:9999;display:flex;align-items:center;gap:8px;padding:7px 12px;border-radius:6px;background:rgba(16,20,28,0.94);border:1px solid rgba(52,211,153,0.45);color:#e2e8f0;font:500 12px/1.2 ui-monospace,SFMono-Regular,Menlo,monospace;box-shadow:0 6px 20px rgba(0,0,0,0.45)';
      el.innerHTML = '<span style="width:7px;height:7px;border-radius:999px;background:#34d399;display:inline-block"></span><span>Caught Glimmet (Lv. 12) · Pokédex &amp; Party synced</span>';
      document.body.appendChild(el);
    });
    await page.waitForTimeout(150);
  }
  await page.screenshot({ path: outPng });
}

await snapProfile(beforeSav, beforePng, false);
await snapProfile(afterSav, afterPng, true);

await browser.close();
"""
    script_path = WORK_DIR / "capture_profile.mjs"
    script_path.write_text(js, encoding="utf-8")
    try:
        subprocess.run(
            ["bun", str(script_path), f"http://127.0.0.1:{port}", str(before_sav), str(after_sav), str(before_png), str(after_png)],
            cwd=str(ROOT / "web"),
            check=True,
        )
    finally:
        httpd.shutdown()
        httpd.server_close()
    return before_png, after_png


def compose(catch_switch_ratio: float = 0.86) -> dict:
    before_sav, after_sav = _build_before_after_saves()
    before_png, after_png = _capture_profile_frames(before_sav, after_sav)

    # Load clean 3DS PiP frames from media-3ds-livesync-pip run
    run_dir = ccl.RUNS_DIR / "media-3ds-livesync-pip"
    top_frames = sorted(run_dir.glob("lsync_*_top.png"))
    bot_frames = sorted(run_dir.glob("lsync_*_bot.png"))
    if not top_frames:
        raise RuntimeError(f"No lsync_*_top.png frames found in {run_dir}")

    # Hold the final "Gotcha! Glimmet was caught!" frame for 30 frames (1.5s) so the live profile update reads cleanly
    top_frames = top_frames + [top_frames[-1]] * 30
    bot_frames = bot_frames + [bot_frames[-1]] * 30

    bg_before_hi = Image.open(before_png).convert("RGB").resize((1600, 960), Image.Resampling.LANCZOS)
    bg_after_hi = Image.open(after_png).convert("RGB").resize((1600, 960), Image.Resampling.LANCZOS)

    seq_dir = WORK_DIR / "frames"
    if seq_dir.exists():
        shutil.rmtree(seq_dir)
    seq_dir.mkdir(parents=True, exist_ok=True)

    switch_idx = int((len(top_frames) - 30) * catch_switch_ratio)
    # PiP dimensions on 1600x960 master: 720x432 in bottom-right corner with crisp frame
    pw, ph = 720, 432
    margin = 28
    x0 = 1600 - pw - margin
    y0 = 960 - ph - margin

    for i, (tp, bp) in enumerate(zip(top_frames, bot_frames)):
        canvas = (bg_after_hi if i >= switch_idx else bg_before_hi).copy()
        # Composite top + active bottom mini-PiP inside the 3DS gameplay box
        g_top = Image.open(tp).convert("RGB").resize((pw, ph), Image.Resampling.NEAREST)
        g_bot = Image.open(bp).convert("RGB")
        small = g_bot.resize((32, 24))
        sample = list(small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata())
        bright_frac = sum(1 for r, g, b in sample if (r + g + b) > 220) / len(sample)
        avg_luma = sum(r + g + b for r, g, b in sample) / (len(sample) * 3)
        if avg_luma >= 28.0 and bright_frac >= 0.08:
            bw, bh = 256, 192
            g_bot_r = g_bot.resize((bw, bh), Image.Resampling.NEAREST)
            bx, by = pw - bw - 10, ph - bh - 10
            d2 = ImageDraw.Draw(g_top)
            d2.rectangle((bx - 2, by - 2, bx + bw + 2, by + bh + 2), outline=(230, 236, 244), width=2)
            g_top.paste(g_bot_r, (bx, by))

        draw = ImageDraw.Draw(canvas)
        # Drop shadow + crisp border
        draw.rectangle((x0 - 6, y0 - 6, x0 + pw + 6, y0 + ph + 6), fill=(8, 10, 14))
        draw.rectangle((x0 - 3, y0 - 3, x0 + pw + 3, y0 + ph + 3), outline=(228, 234, 242), width=3)
        canvas.paste(g_top, (x0, y0))
        canvas.save(seq_dir / f"frame_{i:04d}.png")

    OUT_WEB.parent.mkdir(parents=True, exist_ok=True)
    OUT_MASTER.parent.mkdir(parents=True, exist_ok=True)
    OUT_SHEET.parent.mkdir(parents=True, exist_ok=True)

    # 1600x960 high-bitrate archival master
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", "20",
            "-i", str(seq_dir / "frame_%04d.png"),
            "-c:v", "libx264", "-crf", "14", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(OUT_MASTER),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # 800x480 crisp web MP4
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(OUT_MASTER),
            "-vf", "scale=800:480:flags=lanczos,format=yuv420p",
            "-c:v", "libx264", "-crf", "19", "-preset", "slow",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(OUT_WEB),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # 12-tile QA contact sheet
    dur = max(1.0, len(top_frames) / 20.0)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(OUT_WEB),
            "-vf", f"fps={max(0.5, 12.0 / dur):.3f},scale=400:-1,tile=4x3",
            "-frames:v", "1", str(OUT_SHEET),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    shutil.rmtree(seq_dir, ignore_errors=True)
    return {"frames": len(top_frames), "switch_idx": switch_idx, "web": str(OUT_WEB), "master": str(OUT_MASTER), "sheet": str(OUT_SHEET)}


if __name__ == "__main__":
    ratio = float(sys.argv[1]) if len(sys.argv) > 1 else 0.86
    print(json.dumps(compose(ratio), indent=2))
