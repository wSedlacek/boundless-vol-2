"""Progress controls for the pre-rendered guide and Act I card exports."""
from html import escape


def tracker_input(key: str, *, also: str | None = None, group: str = '', pin: str = '',
                  title: str = '', encounter: bool = False, choice: bool = False,
                  stop_click: bool = False) -> str:
    classes = 'trk-cb'
    if encounter:
        classes += ' trk-enc-cb'
    if choice:
        classes += ' gp-choice-trk'
    attrs = f'data-trk="{escape(key)}"'
    if also is not None:
        attrs += f' data-trk-also="{escape(also)}"'
    if group:
        attrs += f' data-trk-group="{escape(group)}"'
    if pin:
        attrs += f' data-mp="{escape(pin)}"'
    if title:
        attrs += f' title="{escape(title)}"'
    if choice:
        attrs += ' style="display:none" aria-hidden="true"'
    if pin or stop_click:
        attrs += ' onclick="event.stopPropagation()"'
    return f'<input type="checkbox" class="{classes}" {attrs}>'


def progress_checkbox(key: str, title: str, *, label: str = '', small: bool = False,
                      header: str = '', also: str | None = None, group: str = '') -> str:
    classes = ['trk-pill-lbl']
    if small:
        classes.append('trk-pill-sm')
    classes.append('trk-cb-only')
    if header:
        classes.append(header)
    control = tracker_input(key, also=also, group=group)
    return (
        f'<label class="{" ".join(classes)}" onclick="event.stopPropagation()" '
        f'title="{escape(title)}" aria-label="{escape(label or title)}">'
        f'{control}</label>'
    )


def battle_checkbox(keys: list[str], prefix: str, trainer_id: int, plural: str) -> str:
    if len(keys) == 1:
        return progress_checkbox(keys[0], 'Mark battle defeated')
    return progress_checkbox(
        f'{prefix}:{trainer_id}', f'Mark all {len(keys)} {plural} defeated',
        label=f'Mark all {plural} defeated', group=','.join(keys),
    )
