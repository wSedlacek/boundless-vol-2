"""Search and category controls for generated reference directories."""
from html import escape

# Input ID, search callback, category data attribute, category callback.
_FILTERS = {
    'tms': ('', "filterTable(this,'tm-tbl')", '', ''),
    'marts': ('mart-q', 'filterMarts()', 'mcat', 'setMartCat'),
    'moves': ('mv-q', 'filterMoves()', 'mvcat', 'setMoveCat'),
    'legends': ('leg-q', 'filterLegends()', 'lcat', 'setLegendCat'),
    'trades': ('tr-q', 'filterTrades()', 'tcat', 'setTradeCat'),
    'items': ('ki-q', 'filterKeyItems()', 'kcat', 'setKeyItemCat'),
}


def reference_filters(directory: str, placeholder: str, categories: dict[str, str] | None = None) -> str:
    input_id, search, attribute, select = _FILTERS[directory]
    identifier = f' id="{input_id}"' if input_id else ''
    controls = [
        '<div class="filter-bar">',
        f'    <input{identifier} type="search" placeholder="{escape(placeholder)}" oninput="{search}">',
    ]
    for key, label in (categories or {}).items():
        active = ' active' if key == 'all' else ''
        controls.append(
            f'    <button type="button" class="pill-toggle{active}" data-{attribute}="{key}" '
            f"""onclick="{select}(this,'{key}')">{escape(label)}</button>"""
        )
    controls.append('  </div>')
    return '\n'.join(controls)
