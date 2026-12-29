"""The HOME Menu banner as a glTF scene (scene.build): the title screen's
Kyurem from the player's own ROM (Black Kyurem from Black 2, White Kyurem
from White 2), playing an idle loop of its animation (frames 2284 to 2604,
where its pose comes back exactly; the animation ends at 3684, and the
title's CURVE_LOOP_FRAME 7300 is its curve's, not the model's) and turning
on a turntable, the project's black-and-white vortex far behind and its
title in front.

Adapted from GabeSud0/pokeplatinum-3ds's tools/port/banner3d/scene.py (GPL-3.0,
as this project), with what that project learnt on hardware: everything
under an "autorotate" bone that undoes the HOME Menu's spin (one turn per
10 s), each vertex skinned to its one joint with at most 7 joints a part,
normals kept, the logo drawn at 1 texel per screen pixel, everything inside
the band between the HOME Menu's bars (about y 40 to 212 of 240).

Ours, from hardware tests (README.md):
* The animation is 20 s, two of the autorotate's turns: the Kyurem's
  320-frame loop (10.7 s at 30 fps) is played twice in it, in 10 s each,
  and its turntable turns once (one turn per 10 s looked too fast).
* The Kyurem's textures are packed into one 256 x 256 atlas, so it has one
  material and a mesh per joint group: with one material per texture (10)
  it had 24 meshes and froze the HOME Menu (Platinum's working banner has
  11 meshes and 5 materials). Every texture coordinate of these models is
  inside its texture (no tiling), so the atlas is exact; each is pulled in
  half a texel from its slot's edge.
* A material without a texture gets one in its colour (the unlit stage
  samples texture 0; Black Kyurem's lm6 has none).
* One Kyurem only: both (3,824 triangles) froze the HOME Menu.
Standard library only."""
import json, math, os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kyurem_parts, legacy_motion, linalg, nitro, pngio

FPS = 30
LOOP_FIRST, LOOP_LAST = 2284, 2604        # the Kyurem's idle loop (the same pose at both ends)
KEY_STEP = 8                              # a keyframe every 8th frame (the CGFX size)
TOTAL_SECONDS = 20.0                      # two autorotate turns; the Kyurem turns once in it (the user's half speed)
LOOP_SECONDS = 10.0                       # the idle loop, played twice (to_cgfx.py loops each curve)
MAX_JOINTS = 7
TEX_DIV = 2                               # the model's textures at half size (the 512 KB CGFX limit)
# (members of the title's archive a/1/5/8, ARCID_DEMO3D_RESOURCE: model,
# animation; both ROMs have both Kyurems; src/ov162/title.c)
KYUREM_FILES = {"black": (447, 446), "white": (455, 454)}
KYUREM_MAX_SPAN = 20.5                    # banner units across X/Z (clean spin clearance inside viewport & behind logo)
KYUREM_MAX_HEIGHT = 12.8                  # banner units tall (stays inside the HOME Menu's y=40..212 band)
KYUREM_SIZE = KYUREM_MAX_SPAN             # backward-compatible alias
KYUREM_POS = (0.0, 1.35, 0.0)             # centered on the spin axis so mic/HOME Menu rotation spins Kyurem in place
KYUREM_PITCH = 8.0                        # degrees: seen a little from above
KYUREM_YAW = -28.0                        # degrees: heroic 3/4 title-screen pose
BACKDROPS = {"black": "backdrop_black.png", "white": "backdrop_white.png"}
VORTEX = ("vortex.png", 66.0, (0.0, 0.3, -30.0))     # fallback picture, width, centre (YAxial billboard under COMMON)
BACKDROP_HEIGHT = 31.0                    # display height (2.13:1 widescreen stage for 256x64 crystal art)
TITLE = ("title.png", 13.4, (0.0, -2.85, 15.5))      # centered YAxial billboard logo in front of Kyurem (never spins/clips)
TITLE_TALL_WIDTH = 11.8                   # slightly narrower width for 2:1 (256x128) ROM title logos
TITLE_TALL_Y = -2.20                      # vertical center for 2:1 (256x128) ROM title logos so it stays inside safe band


def wing_pose(name, matrix, frame):
    """Fan Black Kyurem's wings around their moving shoulder sockets."""
    if name not in ("l_wing", "r_wing"):
        return matrix
    # Four beats per idle loop. A quicker downstroke and slower recovery
    # start and end at the ROM pose, with no velocity jump at the seam.
    phase = math.tau * ((frame - LOOP_FIRST) % 80) / 80
    stroke = (1 - math.cos(phase + 0.35 * (1 - math.cos(phase)))) / 2
    angle = math.radians(-49 if name == "l_wing" else 49) * stroke
    c, s = math.cos(angle), math.sin(angle)
    result = [row[:] for row in matrix]
    for i in range(3):
        result[0][i] = c * matrix[0][i] - s * matrix[1][i]
        result[1][i] = s * matrix[0][i] + c * matrix[1][i]
    return result


def build_model(nsbmd, nsbca, key_step=KEY_STEP, *, wingbeat=False, tracks=None):
    """(model, rest instance matrices, triangles, per-key instance matrices,
    textures): kyurem_parts.run over the loop's frames only."""
    f = nitro.read_nsbmd(nsbmd)
    model = f["models"][0]
    anim = nitro.read_nsbca(nsbca)[0]
    rest, tris = kyurem_parts.run(model, nitro.object_matrices(model, anim, LOOP_FIRST), True)
    keys = list(range(LOOP_FIRST, LOOP_LAST + 1, key_step))
    if keys[-1] != LOOP_LAST:
        keys.append(LOOP_LAST)
    if tracks:
        # Spend most keys on the 70-frame action. Keep the transition and
        # loop endpoints exact even when the package size budget changes.
        count = len(keys) - 1
        action = round(count * 0.72)
        keys = [LOOP_FIRST + round(140 * i / action) for i in range(action)]
        keys += [LOOP_FIRST + 140 + round(180 * i / (count - action))
                 for i in range(count - action + 1)]
    frames = []
    for fr in keys:
        pose = None
        if tracks:
            pose = legacy_motion.retarget(tracks, (fr - LOOP_FIRST) / 2)
        elif wingbeat:
            pose = lambda name, m: wing_pose(name, m, fr)
        local = nitro.object_matrices(model, anim, LOOP_FIRST if tracks else fr)
        mats, _ = kyurem_parts.run(model, local, False, pose_joint=pose)
        if len(mats) != len(rest):
            raise ValueError("the animation changes the model's matrix layout")
        frames.append(mats)
    images = {}
    for m in model["materials"]:
        if m["texture"] and m["texture"] not in images:
            t = f["textures"][m["texture"]]
            images[m["texture"]] = nitro.decode_texture(t, f["pal_data"], f["palettes"].get(m["palette"], 0))
    return model, rest, tris, keys, frames, images


def half(w, h, rgba, div):
    """A texture at 1/div size (box filter), at least 8 x 8."""
    if div <= 1 or w <= 8 or h <= 8:
        return w, h, rgba
    nw, nh = max(8, w // div), max(8, h // div)
    fx, fy = w // nw, h // nh
    out = bytearray(nw * nh * 4)
    for y in range(nh):
        for x in range(nw):
            acc = [0, 0, 0, 0]
            for dy in range(fy):
                for dx in range(fx):
                    o = ((y * fy + dy) * w + x * fx + dx) * 4
                    for c in range(4):
                        acc[c] += rgba[o + c]
            n = fx * fy
            o = (y * nw + x) * 4
            out[o:o + 4] = bytes(a // n for a in acc)
    return nw, nh, out


def build(tag, nsbmd, nsbca, art, out, key_step=KEY_STEP, title_art=None, backdrop_art=None, emblem=None, *, celebi=None):
    """The scene for Kyurem tag ('black' or 'white') from its model and
    animation (bytes), the art in art (with optional custom title_art or
    backdrop_art PNG), written to out, a keyframe every key_step frames of
    the loop; returns the .gltf."""
    os.makedirs(out, exist_ok=True)
    blob, views, accs = bytearray(), [], []

    def acc(vals, kind, comp=5126, minmax=True):
        n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[kind]
        while len(blob) % 4:
            blob.append(0)
        data = struct.pack("<%d%s" % (len(vals), {5126: "f", 5123: "H", 5121: "B"}[comp]), *vals)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob.extend(data)
        a = {"bufferView": len(views) - 1, "componentType": comp, "count": len(vals) // n, "type": kind}
        if minmax and kind in ("VEC3", "SCALAR"):
            a["min"] = [float(min(vals[i::n])) for i in range(n)]
            a["max"] = [float(max(vals[i::n])) for i in range(n)]
        accs.append(a)
        return len(accs) - 1

    gl = {"asset": {"version": "2.0", "generator": "BW2 3DS banner (kyurem_scene.py)"}, "scene": 0,
          "scenes": [{"nodes": [0]}], "nodes": [{"name": "COMMON", "children": []}], "meshes": [], "materials": [],
          "textures": [], "images": [], "skins": [],
          "samplers": [{"magFilter": 9729, "minFilter": 9729, "wrapS": 10497, "wrapT": 10497},
                       {"magFilter": 9729, "minFilter": 9729, "wrapS": 33071, "wrapT": 33071}]}

    def node(parent, **kw):
        gl["nodes"].append(kw)
        i = len(gl["nodes"]) - 1
        gl["nodes"][parent].setdefault("children", []).append(i)
        return i

    def texture(w, h, rgba, name, clamp=True):
        pngio.write(os.path.join(out, f"{name}.png"), w, h, rgba)
        gl["images"].append({"uri": f"{name}.png", "name": name})
        gl["textures"].append({"sampler": 1 if clamp else 0, "source": len(gl["images"]) - 1})
        return len(gl["textures"]) - 1

    def material(name, tex, mode):
        m = {"name": name, "alphaMode": mode, "doubleSided": False,
             "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1], "metallicFactor": 0, "roughnessFactor": 1}}
        if tex is not None:
            m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": tex}
        if mode == "MASK":
            m["alphaCutoff"] = 0.5
        gl["materials"].append(m)
        return len(gl["materials"]) - 1

    def card(parent, name, picture, width, center, height=None):
        pic_path = picture if os.path.isabs(picture) or os.path.isfile(picture) else os.path.join(art, picture)
        w, h, rgba = pngio.read(pic_path)
        if w < 8 or h < 8 or (w & (w - 1)) or (h & (h - 1)):
            raise ValueError(f"{name} texture dimensions must be powers of two >= 8 (got {w}x{h})")
        mat = material(name, texture(w, h, rgba, name), "BLEND")
        if height is None:
            height = width * h / w
        cx, cy, cz = center
        x0, x1, y0, y1 = cx - width / 2, cx + width / 2, cy - height / 2, cy + height / 2
        gl["meshes"].append({"name": name, "primitives": [{"attributes": {
            "POSITION": acc([x0, y0, cz, x1, y0, cz, x1, y1, cz, x0, y1, cz], "VEC3"),
            "NORMAL": acc([0, 0, 1] * 4, "VEC3"), "TEXCOORD_0": acc([0, 1, 1, 1, 1, 0, 0, 0], "VEC2")},
            "indices": acc([0, 1, 2, 0, 2, 3], "SCALAR", 5123), "material": mat}]})
        return node(parent, name=name, mesh=len(gl["meshes"]) - 1)

    # Keep backdrop ("vortex") and title card ("title") as direct children of
    # COMMON at origin (0, 0, 0) so to_cgfx.py can mark them YAxial billboards:
    # they stay locked facing the viewer even when the HOME Menu or microphone
    # rotates the banner, while Kyurem spins cleanly under autorotate.
    face = node(0, name="autorotate")
    if backdrop_art is not None:
        backdrop_picture = os.fspath(backdrop_art)
    else:
        themed = os.path.join(art, BACKDROPS.get(tag, VORTEX[0]))
        backdrop_picture = themed if os.path.isfile(themed) else VORTEX[0]
    card(0, "vortex", backdrop_picture, VORTEX[1], VORTEX[2], height=BACKDROP_HEIGHT)

    samplers, channels = [], []

    def animate(nd, path, values, kind, t_acc):
        samplers.append({"input": t_acc, "output": acc(values, kind, minmax=False), "interpolation": "LINEAR"})
        channels.append({"sampler": len(samplers) - 1, "target": {"node": nd, "path": path}})

    stacked = celebi is not None or (emblem == "boundless" and tag == "black")
    tracks = legacy_motion.load() if stacked and celebi is None else None
    if celebi is not None:
        placement = (9.25, (0.0, 2.15, 0.0), -7.0, 43.0)
    elif stacked:
        # Keep the wings below the top bar and the claws just behind the wordmark.
        placement = (14.7, (0.35, 1.95, 0.0), 3.0, -44.0)
    elif emblem:
        placement = (18.6, (9.35, 0.6, 0.0), KYUREM_PITCH, -51.0)
    else:
        placement = (KYUREM_MAX_SPAN, KYUREM_POS, KYUREM_PITCH, KYUREM_YAW)
    for width, pos, pitch_d, yaw_d in (placement,):
        if celebi is not None:
            model, inst, tris, frames, images = celebi
            times = [i * 2.5 / (len(frames)-1) for i in range(len(frames))]
        else:
            model, inst, tris, keys, frames, images = build_model(nsbmd, nsbca, key_step, wingbeat=stacked, tracks=tracks)
            duration = 5.0 if tracks else LOOP_SECONDS
            times = [(k - LOOP_FIRST) * duration / (LOOP_LAST - LOOP_FIRST) for k in keys]
        mats = model["materials"]
        world = lambda v: linalg.point(inst[v[0]], v[1])
        pts = [world(v) for _, t in tris for v in t]
        lo = [min(p[k] for p in pts) for k in range(3)]
        hi = [max(p[k] for p in pts) for k in range(3)]
        span_xz = max(hi[0] - lo[0], hi[2] - lo[2], 1e-4)
        span_y = max(hi[1] - lo[1], 1e-4)
        scale = min(width / span_xz, KYUREM_MAX_HEIGHT / span_y)
        pitch = math.radians(pitch_d)
        yaw = math.radians(yaw_d)
        mid = [(lo[k] + hi[k]) / 2 for k in range(3)]
        # the root tilts it toward the viewer; the spin node under it turns it once per animation
        # around its own vertical (to_cgfx.py writes that curve: a member whose name ends "_spin");
        # center applies the initial heroic 3/4 yaw around mid without adding an extra bone.
        q_pitch = [math.sin(pitch / 2), 0, 0, math.cos(pitch / 2)]
        q_yaw = [0.0, math.sin(yaw / 2), 0.0, math.cos(yaw / 2)]
        t_center = linalg.apply(linalg.quat_matrix(q_yaw), [-mid[0], -mid[1], -mid[2]])
        root = node(face, name=f"{tag}Root", translation=list(pos), rotation=q_pitch, scale=[scale] * 3)
        spin = root
        if not emblem:
            spin = node(root, name=f"{tag}_spin")
            animate(spin, "rotation", [0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0], "VEC4", acc([0.0, TOTAL_SECONDS], "SCALAR"))
        center = node(spin, name=f"{tag}Center", translation=t_center, rotation=q_yaw)

        # each material's picture: its texture at 1/TEX_DIV, or 8 x 8 of its colour
        pics = {}
        for i, m in enumerate(mats):
            if m["texture"]:
                pics[i] = half(*images[m["texture"]], 1 if celebi is not None else TEX_DIV)
            else:
                col = bytes(int(255 * c) for c in m["diffuse"]) + b"\xff"
                pics[i] = (8, 8, bytearray(col * 64))
        # shelf packing, tallest first, into AW x AH
        AW = AH = 256
        slots, x, y, row_h = {}, 0, 0, 0
        for i in sorted(pics, key=lambda k: (-pics[k][1], -pics[k][0])):
            w, h, _ = pics[i]
            if x + w > AW:
                x, y, row_h = 0, y + row_h, 0
            if y + h > AH:
                raise ValueError(f"{tag}'s textures don't fit a {AW} x {AH} atlas")
            slots[i] = (x, y)
            x += w
            row_h = max(row_h, h)
        atlas = bytearray(AW * AH * 4)
        for i, (sx, sy) in slots.items():
            w, h, rgba = pics[i]
            for row in range(h):
                o = ((sy + row) * AW + sx) * 4
                atlas[o:o + w * 4] = rgba[row * w * 4:(row + 1) * w * 4]
        opaque = all(atlas[o + 3] == 255 for i, (sx, sy) in slots.items() for row in range(pics[i][1])
                     for o in range(((sy + row) * AW + sx) * 4, ((sy + row) * AW + sx + pics[i][0]) * 4, 4))
        atlas_mat = material(f"{tag}_atlas", texture(AW, AH, atlas, f"{tag}_atlas"), "OPAQUE" if opaque else "MASK")

        def atlas_uv(mat, uv):
            w, h, _ = pics[mat]
            sx, sy = slots[mat]
            u = min(max(uv[0], 0.5 / w), 1 - 0.5 / w)
            v = min(max(uv[1], 0.5 / h), 1 - 0.5 / h)
            return ((sx + u * w) / AW, (sy + v * h) / AH)

        # Put each animated joint in a neutral basis so the head lift
        # never crosses the Euler singularity of the DS bind orientation.
        # Keep original matrices for baking world-space vertices and normals.
        bind = inst
        if tracks:
            bind = [linalg.trs([row[3] for row in m[:3]]) for m in inst]
            correction = [linalg.mul(linalg.inverse(m), b) for m, b in zip(inst, bind)]
            frames = [[linalg.mul(m, c) for m, c in zip(fr, correction)] for fr in frames]
        jnodes = []
        for i, M in enumerate(bind):
            t, q, s = linalg.decompose(M)
            jnodes.append(node(center, name=f"{tag}j{i}", translation=t, rotation=q, scale=s))
        groups = []
        for mat, t in sorted(tris, key=lambda x: sorted({v[0] for v in x[1]})):
            js = {v[0] for v in t}
            for g in groups:
                if len(g[0] | js) <= MAX_JOINTS:
                    g[0] |= js
                    g[1].setdefault(mat, []).append(t)
                    break
            else:
                groups.append([set(js), {mat: [t]}])
        for gi, (js, bymat) in enumerate(groups):
            joints = sorted(js)
            jidx = {j: k for k, j in enumerate(joints)}
            P, N, UV, J, Wt, IDX, seen = [], [], [], [], [], [], {}
            for mat, ts in bymat.items():
                for t in ts:
                    for v in t:
                        w = world(v)
                        n = linalg.normalize(linalg.apply(linalg.upper3(inst[v[0]]), v[4]))
                        uv = atlas_uv(mat, v[2])
                        key = (v[0], tuple(round(x, 4) for x in w), tuple(round(x, 5) for x in uv),
                               tuple(round(x, 3) for x in n))
                        if key not in seen:
                            seen[key] = len(seen)
                            P += w; N += n; UV += [uv[0], uv[1]]
                            J += [jidx[v[0]], 0, 0, 0]; Wt += [1.0, 0.0, 0.0, 0.0]
                        IDX.append(seen[key])
            prims = [{"attributes": {"POSITION": acc(P, "VEC3"), "NORMAL": acc(N, "VEC3"),
                                     "TEXCOORD_0": acc(UV, "VEC2"), "JOINTS_0": acc(J, "VEC4", 5121, False),
                                     "WEIGHTS_0": acc(Wt, "VEC4", 5126, False)},
                      "indices": acc(IDX, "SCALAR", 5123), "material": atlas_mat}]
            ibm = []
            for j in joints:
                inv = linalg.inverse(bind[j])
                ibm += [inv[r][c] for c in range(4) for r in range(4)]
            gl["skins"].append({"name": f"{tag}part{gi}", "joints": [jnodes[j] for j in joints],
                                "inverseBindMatrices": acc(ibm, "MAT4", minmax=False)})
            gl["meshes"].append({"name": f"{tag}part{gi}", "primitives": prims})
            node(center, name=f"{tag}part{gi}", mesh=len(gl["meshes"]) - 1, skin=len(gl["skins"]) - 1)

        # the joints' animation over the loop (its keys at their own times; to_cgfx.py loops each curve)
        t_acc = acc(times, "SCALAR")
        for i, jn in enumerate(jnodes):
            trs = [linalg.decompose(fr[i]) for fr in frames]
            first = trs[0]
            # Only the side-by-side stock emblems hold the opening pose.
            poses = [first] * len(trs) if emblem and not stacked else trs
            if all(linalg.close(x[0] + x[1] + x[2], first[0] + first[1] + first[2], atol=1e-4) for x in trs):
                continue
            if any(not linalg.close(x[0], first[0], atol=1e-3) for x in trs):
                animate(jn, "translation", [c for x in poses for c in x[0]], "VEC3", t_acc)
            if any(not linalg.close(x[1], first[1], atol=1e-5) for x in trs):
                animate(jn, "rotation", [c for x in poses for c in x[1]], "VEC4", t_acc)
            if any(not linalg.close(x[2], first[2], atol=5e-3) for x in trs):
                animate(jn, "scale", [c for x in poses for c in x[2]], "VEC3", t_acc)

    title_picture = os.fspath(title_art) if title_art is not None else TITLE[0]
    title_pic_path = (
        title_picture if os.path.isabs(title_picture) or os.path.isfile(title_picture)
        else os.path.join(art, title_picture)
    )
    tw, th, _ = pngio.read(title_pic_path)
    if th * 3 >= tw:
        title_width = TITLE_TALL_WIDTH
        title_center = (TITLE[2][0], TITLE_TALL_Y, TITLE[2][2])
    else:
        title_width = TITLE[1]
        title_center = TITLE[2]
    if emblem:
        import title_mesh

        _, _, pixels = pngio.read(title_pic_path)
        positions, normals, uv, indices = title_mesh.geometry(emblem)
        mat = material("title", texture(tw, th, pixels, "title"), "BLEND")
        gl["meshes"].append({"name": "title", "primitives": [{"attributes": {
            "POSITION": acc(positions, "VEC3"),
            "NORMAL": acc(normals, "VEC3"),
            "TEXCOORD_0": acc(uv, "VEC2")},
            "indices": acc(indices, "SCALAR", 5123), "material": mat}]})
        node(face, name="titleAnchor" if stacked else "logoPivot", mesh=len(gl["meshes"])-1,
             translation=[0.0, -4.02, 6.0] if stacked else [-6.4, 0.0, 4.0],
             scale=[0.82] * 3 if stacked else [1.0] * 3)
    else:
        card(0, "title", title_pic_path, title_width, title_center)
    # the autorotate's own curve is written by to_cgfx.py; this gives it a member and the animation its length
    animate(face, "rotation", [0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0], "VEC4", acc([0.0, TOTAL_SECONDS], "SCALAR"))
    gl["animations"] = [{"name": "COMMON", "samplers": samplers, "channels": channels}]
    gl["bufferViews"], gl["accessors"] = views, accs
    gl["buffers"] = [{"uri": "banner.bin", "byteLength": len(blob)}]
    with open(os.path.join(out, "banner.bin"), "wb") as f:
        f.write(blob)
    path = os.path.join(out, "banner.gltf")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(gl, f)
    return path
