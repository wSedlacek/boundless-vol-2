"""Check both ends of the starter overlay and the script that resumes it."""
from pathlib import Path
import re
import unittest


class StarterTransitionTests(unittest.TestCase):
    def test_black_reveals_and_one_shot_field_return(self):
        patch = next((Path(__file__).resolve().parents[2] / 'patches/pokebw2').glob('0008-*')).read_text()
        def additions(path):
            section = patch.split('+++ b/' + path + '\n', 1)[1].split('diff --git', 1)[0]
            return '\n'.join(line[1:] for line in section.splitlines() if line.startswith('+'))

        overlay = additions('src/app/pokemon_select/pokemon_select.c')
        fades = re.findall(r'GFL_FadeSet\((.*?)\);', overlay)
        both = 'FADE_ENGINE_A_BLACK | FADE_ENGINE_B_BLACK'
        self.assertCountEqual(fades, [f'{both}, 16, 16, 0', 'FADE_ENGINE_A_BLACK, 16, 0, 2',
                                      'FADE_ENGINE_B_BLACK, 16, 0, 2', f'{both}, 0, 16, 2'])
        self.assertIn('env->returningFromStarter = TRUE;', additions('src/field/script/script_command_proc.c'))
        fade = additions('src/field/script/script_command_fade.c')
        self.assertLess(fade.index('FIELD_FADE_TYPE_IN_QUICK, !env->returningFromStarter'),
                        fade.index('env->returningFromStarter = FALSE;'))
