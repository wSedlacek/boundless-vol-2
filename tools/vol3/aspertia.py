"""Aspertia Lookout in the trilogy. Keep the grass/fire/water branch indices."""
import struct

from tools.vol2.vol2_lib import patch_gen5_dialogue_table

PARTNERS = (
    ('Chikorita', 152, 'Meganium', 'Bold',
     'Set up Reflect to soften physical hits, then heal Meganium with Synthesis.',
     'Triage gives Giga Drain priority. Add Big Root to recover more HP with each hit.',
     'Hugh brings Tepig. A Water type resists its Fire moves and can hit back hard.'),
    ('Torchic', 255, 'Blaziken', 'Adamant',
     'Raise Blaziken’s Attack with Bulk Up, then strike with Blaze Kick or Close Combat.',
     'With Speed Boost, use Detect to gain Speed safely. Charcoal powers up Blaze Kick.',
     'Hugh brings Oshawott. Look for a Grass type on the way to Floccesy to counter it.'),
    ('Froakie', 710, 'Greninja', 'Timid',
     'Use Greninja’s Speed to strike first with Scald or catch Grass types with Ice Beam.',
     'Protean gives Ice Beam a same-type bonus. NeverMeltIce boosts its power further.',
     'Hugh brings Snivy. A Flying type can resist its Grass moves and hit back with Peck.'),
)


def lookout_script(raw: bytes) -> bytes:
    script = bytes(raw)
    for original, (_, species, *_) in zip((495, 498, 501), PARTNERS, strict=True):
        def grant(rom_species: int) -> bytes:
            return struct.pack('<HHHHBHHBH', 40, 0x8025, rom_species, 87, 1, rom_species, 87, 2, rom_species)
        pattern = grant(original)
        if script.count(pattern) != 1:
            raise ValueError(f'Unexpected Aspertia starter branch for {original}')
        script = script.replace(pattern, grant(species))
        # Later conversations name the player's partner in slot 2 and Hugh's in slot 3.
        player_name = struct.pack('<HBH', 87, 2, original)
        if script.count(player_name) != 3:
            raise ValueError(f'Unexpected Aspertia dialogue branches for {original}')
        script = script.replace(player_name, struct.pack('<HBH', 87, 2, species))
    return script


def lookout_dialogue(raw: bytes) -> bytes:
    return patch_gen5_dialogue_table(raw, {
        48: "Bianca: And here's your very own\nPokédex![PAGE]"
            "Prof. Juniper tuned up an old one\nfrom a close friend of mine two[SCROLL]"
            "years ago![PAGE]"
            "Mind the little scratch on the\ncorner! He dropped it in caves.[PAGE]"
            "Go add your own journey right\nalongside his!",
    })
