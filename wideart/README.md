# Widescreen art and layout

The upper LCD is `400×240` (`320×192` logical canvas at uniform `1.25×` scale; canonical DS `256×192` sits at logical
columns `32..287`, with `32` logical pixels of margin per side). The lower LCD scales `256×192` uniformly `1.25×` to
fill `320×240`.

Locally extracted game assets stay under ignored `build/` and are never committed. Project-authored widescreen assets
(such as the wide Unova habitat map integrated via `port/0005`) follow these composition rules:

| Content | Widescreen Approach | Acceptance Rule |
| --- | --- | --- |
| **Field & battle 3D** | Widened camera projection rendering existing scene geometry. | Zero missing objects; canonical `256×192` capture unaffected. |
| **UI panels & text windows** | Anchor panels/frames to outer edges, extend verified repeatable border strips, and render text in native presentation bounds. | Labels, cursors, prompts, and lower touch rects remain aligned. |
| **Repeating grids, gradients & flat BGs** | Continue verified tile periods or gradient parameters (`SHOW` / `COPY`). | Seamless across scrolls, fades, and weather. |
| **Title logo & GPU captures** | Keep logos centered and proportional; capture wide `320×192` scenes (`CAP_TEX_H=512`) alongside canonical CPU readbacks. | No solid-color edge smearing or 30 Hz width flicker. |
| **Prerendered movies & stills** | Recompose unused source columns/layers where present; supply authored margin art where original data ends at 256 px. | Preserve proportions and characters; never stretch or mirror. |

See [docs/3ds/WIDESCREEN_UI.md](../docs/3ds/WIDESCREEN_UI.md) for current layout coverage and open authored-art items.
