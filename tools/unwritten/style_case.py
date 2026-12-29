"""Pack the player outfits from the pinned Definitive patch into Unwritten's private pak."""

import struct
from pathlib import Path

from ndspy.narc import NARC
from ndspy.texture import NSBTX

from tools.nds.build_patch import patch_gen5_text_table
from tools.nds.patch_features import DEF_BASE_ROM_PATH, DEF_EXPECTED_ROM_SHA256
from tools.workspace import sha256_file

# Stylist order. Native throw groups precede the 24 adapted groups at 36..59.
THROWS = (0, 1, 36, 11, 12, 37, 5, 6, 16, *range(38, 52), 7, *range(52, 60))


def _align_roxie(models: list[bytes]) -> None:
    # Front poses in the pinned stylist sheets have the head two pixels
    # right of the body. The neck row changes with the animation's bob.
    for bank, poses in (
        (0, {3: 20, 4: 19, 5: 19, 15: 19, 16: 19, 17: 19}),  # walk and run
        (1, {3: 19, 4: 19, 5: 19, 13: 19}),  # bike
        (2, {1: 20}),  # Surf
        (4, {0: 20, 1: 22}),  # save
    ):
        sheet = NSBTX(models[bank])
        for frame, neck in poses.items():
            texture = sheet.textures[frame][1]
            if (texture.width, texture.height, len(texture.data1)) != (32, 32, 512):
                raise ValueError("Unexpected Roxie texture layout")
            pixels = bytearray(texture.data1)
            # Each 4bpp byte holds two neighbors. Keep the outer shoulder
            # pixels on the last row, where the hair meets the shirt.
            for row in range(neck):
                start = row * 16
                if pixels[start]:
                    raise ValueError("Roxie head correction would clip the sprite")
                pixels[start : start + 16] = pixels[start + 1 : start + 16] + b"\0"
            start = neck * 16
            pixels[start + 6 : start + 10] = pixels[start + 7 : start + 11]
            if bank != 1 and pixels[start + 12] == 0x0D:
                if not (pixels[start + 11] & 0x0F):
                    pixels[start + 11] |= 0x0D
                pixels[start + 12] = 0
            texture.data1 = bytes(pixels)
        models[bank] = sheet.save()


def install(rom):
    from tools.unwritten import build_unwritten_pak as pak

    source = Path(DEF_BASE_ROM_PATH)
    if not source.exists():
        from tools.unwritten.base_definitive_moves import load_clean_and_definitive_roms

        load_clean_and_definitive_roms()
    if sha256_file(source) != DEF_EXPECTED_ROM_SHA256:
        raise ValueError("Style Case requires the pinned Definitive Edition ROM")

    def bank(path):
        return NARC(pak.read_nds_nitrofs_file(source, path)).files

    ow, cards, backs = map(bank, ("a/0/4/8", "a/0/3/9", "a/0/7/2"))
    if (len(ow), len(cards), len(backs)) != (4278, 643, 480):
        raise ValueError("Unexpected stylist graphics layout")
    models, portraits, throws, previews = [], [], [], []
    for look, group in enumerate(THROWS):
        # The last eight looks were appended after both original walk and bike banks.
        walk = 3990 + look if look < 24 else 4038 + look - 24
        bike = walk + (24 if look < 24 else 8)
        outfit = [ow[walk], ow[bike], *ow[4054 + look : 4278 : 32]]
        if look == 15:
            _align_roxie(outfit)
        models.extend(outfit)
        sheet = NSBTX(outfit[0])
        palette = sheet.palettes[0][1].colors
        frames = [bytes(tex.data1) for _, tex in sheet.textures[:12]]
        if (
            len(palette) != 16
            or len(frames) != 12
            or any(len(f) != 512 for f in frames)
        ):
            raise ValueError(f"Bad walking sheet for look {look}")
        previews.append(
            struct.pack("<16H", *(r | g << 5 | b << 10 for r, g, b, _ in palette))
            + b"".join(frames)
        )
        graphic = 98 + look if look < 24 else 507 + look - 24
        pal = 123 + 16 * look if look < 24 else 515 + 16 * (look - 24)
        portraits.extend([cards[graphic], *cards[pal : pal + 16]])
        throws.extend(backs[group * 8 : group * 8 + 8])

    for path, first, files in (
        ("a/0/4/8", 6000, models),
        ("a/0/3/9", 256, portraits + [cards[122]] + previews),
        ("a/0/7/2", 512, throws),
    ):
        pak.save_narc(
            rom, path, pak.pad_and_extend_narc(pak.load_narc(rom, path), first, files)
        )

    text = pak.load_narc(rom, "a/0/0/2")
    text[64] = patch_gen5_text_table(text[64], {622: "Style Case"})
    text[63] = patch_gen5_text_table(
        text[63],
        {622: "A case for outfits you find and earn.\nUse it to try on a new look."},
    )
    pak.save_narc(rom, "a/0/0/2", text)
    items = pak.load_narc(rom, "a/0/2/4")
    if items[622][8:10] != b"\x1f\x02":
        raise ValueError("Expected the unused key item in slot 622")
    item = bytearray(items[622])
    item[8] |= 0x20  # Important, never give or toss.
    items[622] = bytes(item)
    pak.save_narc(rom, "a/0/2/4", items)
    return {
        "looks": len(previews),
        "field_files": len(models),
        "throw_files": len(throws),
    }
