"""Build Unwritten's upper LCD overlays from the locally packed title banks."""

from pathlib import Path

from PIL import Image, ImageFilter

from tools.port import build_title_hd as hd

ART = Path(__file__).resolve().parents[2] / "compat/unwritten/art"


def _native(layer: Image.Image, width: int) -> Image.Image:
    size = (width, round(layer.height * width / layer.width))
    return hd._premul_lanczos_resize(hd._xbrz_4x_image(layer), size)


def opening_frames(logo: Image.Image, *, light: bool = False) -> dict[int, Image.Image]:
    # Both BW2 movies bake the edition into frames 107–187, including the outgoing zoom.
    background = "white" if light else "black"
    flash = Image.new("RGB", (256, 160), "#ffdec0" if light else "#adf5ff")
    frames = {}
    for i in range(107, 188):
        zoom = max(0, i - 183)
        width = 224 + 24 * zoom * zoom
        card = Image.new("RGB", (256, 160), background)
        mark = logo.resize((width, width // 2), Image.Resampling.LANCZOS)
        card.paste(mark, (128 - width // 2, 80 - width // 4), mark)
        if i < 123:
            card = Image.blend(card, flash, ((123 - i) / 16) ** 2)
        elif zoom:
            card = Image.blend(card, Image.new("RGB", card.size, background), zoom / 5)
        frames[i] = card
    return frames


def stage_title_art(pak: Path, manifest: Path, out: Path, *, preview_dir: Path | None = None) -> None:
    _, narc = hd.rom.file_from_pak(pak, manifest, hd.TITLE_ARCHIVE_PATH)
    if not hd.rom.narc_member(narc, 7 * hd.BANK_STRIDE - 1):
        raise ValueError("Rebuild the Unwritten pack with all seven title scenes")
    out.mkdir(parents=True, exist_ok=True)
    base = hd.decode_logo_canvas(narc, 2 * hd.BANK_STRIDE)
    wordmark = _native(base.crop((29, 33, 225, 105)), 216)
    signature = Image.open(ART / "title_unwritten.png").convert("RGBA")

    def write(name: str, version: Image.Image | None, bank: int) -> None:
        logo = Image.new("RGBA", (hd.TOP_W, hd.TOP_H))
        offset = 22 if version is None else 0
        logo.alpha_composite(wordmark, (92, 14 + offset))
        logo.alpha_composite(signature, ((hd.TOP_W - signature.width) // 2, 82 + offset))
        if version is not None:
            logo.alpha_composite(version, ((hd.TOP_W - version.width) // 2, 111))
        prompt = _native(hd.decode_press_start_canvas(narc, bank * hd.BANK_STRIDE), hd.PS_NATIVE_W)
        if name in ("logo_unwritten.bin", "logo_gold.bin", "logo_platinum.bin"):
            # Keep the moving sky visible through the prompt.
            shadow = Image.new("RGBA", prompt.size)
            shadow.putalpha(prompt.getchannel("A").filter(ImageFilter.MaxFilter(3)))
            prompt = Image.alpha_composite(shadow, prompt)
        preview = preview_dir / Path(name).with_suffix(".png") if preview_dir else None
        blob = hd.pack_title_overlay(logo, prompt, preview, light=bank in (1, 3))
        (out / name).write_bytes(blob)

    for bank, name in hd.VARIANTS:
        edition = ("black2", "white2", "black", "white")[bank]
        write(name, Image.open(ART / f"title_{edition}.png").convert("RGBA"), bank)
    for chapter in ("gold", "platinum"):
        write(f"logo_{chapter}.bin", Image.open(ART / f"title_{chapter}.png").convert("RGBA"), 0)
    write("logo_unwritten.bin", None, 0)
