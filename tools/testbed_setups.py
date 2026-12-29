#!/usr/bin/env python3
"""Pre-recorded Setup Scripts / Recipes Runner for the pokemon-unwritten Live Testbed.

Executes reusable, versioned setup recipes from `tests/replays/setups.json` over
the live LiveSync v3 WebSocket protocol (`TestbedClient`), working identically on:
  - Nintendo DS (`tools/nds/nds_testbed_server.py`, libretro melonDS DS)
  - New Nintendo 3DS (`resident-debug`, hidden Azahar sandbox or LAN hardware)

Each setup combines:
  - Pre-recorded input sequences (`tap`, `hold`, `touch`, `wait`, `macro`,
    `repeat`, parameterized `switch` branches such as starter selection)
  - State-synchronized loops (`advance_until`, `wait_until`) that stop the
    instant the live game state hits the target condition (e.g. `in_overworld`,
    `in_battle`, `battle_command_ready`, `has_party`)
  - Optional live debug RPCs (`rpc`, `savestate_save`) for deterministic mock
    battle / sandbox setups
  - Declarative `expect` post-conditions verified automatically when done
"""
from __future__ import annotations

import json
import re
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "tools"), str(ROOT / "tools" / "nds"), str(ROOT / "tools" / "port")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import testbed  # noqa: E402
import testbed_client  # noqa: E402

SETUPS_PATH = ROOT / "tests" / "replays" / "setups.json"
VALID_BOOT_MODES = frozenset({"continue", "cgear_no", "none"})
VALID_STEP_KEYS = frozenset({
    "wait", "tap", "hold", "touch", "macro", "repeat", "switch",
    "advance_until", "wait_until", "rpc", "shot", "savestate_save", "speed",
})

_TEMPLATE_FULL_RE = re.compile(r"^\{([a-zA-Z_][a-zA-Z0-9_]*)\}$")
_TEMPLATE_SUB_RE = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


def load_setups_doc(path: Path = SETUPS_PATH) -> dict:
    if not path.is_file():
        return {"schema": 1, "setups": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def list_setups(
    *,
    platform: str | None = None,
    tag: str | None = None,
    path: Path = SETUPS_PATH,
) -> dict[str, dict]:
    doc = load_setups_doc(path)
    out: dict[str, dict] = {}
    for name, spec in sorted(doc.get("setups", {}).items()):
        plats = tuple(spec.get("platforms", ("nds", "3ds")))
        if platform == "both" and not ("nds" in plats and "3ds" in plats):
            continue
        if platform in testbed.PLATFORMS and platform not in plats:
            continue
        if tag and tag not in spec.get("tags", ()):
            continue
        out[name] = spec
    return out


def resolve_setup_name(setups: dict[str, dict], query: str) -> str | None:
    if query in setups:
        return query
    for canonical, spec in setups.items():
        if query in spec.get("aliases", ()):
            return canonical
    return None


def get_setup(name: str, *, path: Path = SETUPS_PATH) -> tuple[str, dict]:
    setups = load_setups_doc(path).get("setups", {})
    canonical = resolve_setup_name(setups, name)
    if canonical is None:
        avail = ", ".join(sorted(setups.keys()))
        raise KeyError(f"unknown setup {name!r} (available: {avail})")
    return canonical, setups[canonical]


def _coerce_param_value(raw: Any, default: Any) -> Any:
    if isinstance(default, bool):
        if isinstance(raw, bool):
            return raw
        low = str(raw).strip().lower()
        if low in ("1", "true", "yes", "on"):
            return True
        if low in ("0", "false", "no", "off"):
            return False
        raise ValueError(f"invalid bool value {raw!r}")
    if isinstance(default, int):
        return int(str(raw), 0) if isinstance(raw, str) else int(raw)
    return raw


def parse_param_overrides(items: list[str] | None) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError(f"invalid --param {item!r}; expected key=value")
        k, v = item.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def resolve_setup_params(spec: dict, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    declared = spec.get("params") or {}
    resolved: dict[str, Any] = {}
    for key, meta in declared.items():
        if isinstance(meta, dict):
            resolved[key] = meta.get("default")
        else:
            resolved[key] = meta

    for key, raw_val in (overrides or {}).items():
        if key not in declared:
            resolved[key] = raw_val
            continue
        meta = declared[key]
        default = meta.get("default") if isinstance(meta, dict) else meta
        val = _coerce_param_value(raw_val, default)
        if isinstance(meta, dict) and meta.get("choices"):
            if val not in meta["choices"]:
                raise ValueError(
                    f"invalid value {val!r} for param {key!r} (expected one of {meta['choices']})"
                )
        resolved[key] = val
    return resolved


def _render_templates(obj: Any, params: dict[str, Any]) -> Any:
    if isinstance(obj, str):
        m = _TEMPLATE_FULL_RE.match(obj)
        if m and m.group(1) in params:
            return params[m.group(1)]
        return _TEMPLATE_SUB_RE.sub(
            lambda match: str(params[match.group(1)]) if match.group(1) in params else match.group(0),
            obj,
        )
    if isinstance(obj, list):
        return [_render_templates(x, params) for x in obj]
    if isinstance(obj, dict):
        return {k: _render_templates(v, params) for k, v in obj.items()}
    return obj


def validate_setups_doc(doc: dict) -> list[str]:
    """Validate `tests/replays/setups.json` structure; returns a list of errors."""
    errors: list[str] = []
    if doc.get("schema") != 1:
        errors.append(f"expected schema=1, got {doc.get('schema')!r}")
    setups = doc.get("setups")
    if not isinstance(setups, dict) or not setups:
        errors.append("missing or empty 'setups' mapping")
        return errors

    def _check_steps(prefix: str, steps: Any) -> None:
        if not isinstance(steps, list):
            errors.append(f"{prefix}: steps must be a list")
            return
        for idx, st in enumerate(steps):
            if not isinstance(st, dict):
                errors.append(f"{prefix}[{idx}]: step must be an object")
                continue
            matched = VALID_STEP_KEYS.intersection(st.keys())
            if not matched:
                errors.append(f"{prefix}[{idx}]: step has no recognized op key ({sorted(st.keys())})")
            if "repeat" in st and "steps" in st:
                _check_steps(f"{prefix}[{idx}].steps", st["steps"])
            if "switch" in st:
                cases = st.get("cases")
                if not isinstance(cases, dict) or not cases:
                    errors.append(f"{prefix}[{idx}]: switch requires non-empty 'cases'")
                else:
                    for ck, csteps in cases.items():
                        _check_steps(f"{prefix}[{idx}].cases[{ck}]", csteps)
                if "default" in st:
                    _check_steps(f"{prefix}[{idx}].default", st["default"])
            if "advance_until" in st and "steps" in st:
                _check_steps(f"{prefix}[{idx}].steps", st["steps"])

    for name, spec in setups.items():
        if not isinstance(spec, dict):
            errors.append(f"{name}: spec must be an object")
            continue
        plats = spec.get("platforms")
        if not isinstance(plats, list) or not plats:
            errors.append(f"{name}: missing platforms list")
        else:
            for p in plats:
                if p not in testbed.PLATFORMS:
                    errors.append(f"{name}: invalid platform {p!r}")
        if not spec.get("save"):
            errors.append(f"{name}: missing 'save'")
        boot = spec.get("boot", "continue")
        if boot not in VALID_BOOT_MODES:
            errors.append(f"{name}: invalid boot mode {boot!r}")
        boot_by_plat = spec.get("boot_by_platform") or {}
        for bp, bmode in boot_by_plat.items():
            if bp not in testbed.PLATFORMS or bmode not in VALID_BOOT_MODES:
                errors.append(f"{name}: invalid boot_by_platform entry {bp!r}: {bmode!r}")
        if "steps" in spec:
            _check_steps(f"{name}.steps", spec["steps"])
        sbp = spec.get("steps_by_platform")
        if sbp is not None:
            if not isinstance(sbp, dict):
                errors.append(f"{name}: steps_by_platform must be an object")
            else:
                for p, psteps in sbp.items():
                    _check_steps(f"{name}.steps_by_platform[{p}]", psteps)
        if "steps" not in spec and not sbp:
            errors.append(f"{name}: must define 'steps' or 'steps_by_platform'")
    return errors


# ---------------------------------------------------------------------------
# Condition & Post-Condition Evaluators
# ---------------------------------------------------------------------------

def evaluate_condition(
    cond: str | dict[str, Any],
    state: dict[str, Any],
    *,
    has_battle_field: bool = True,
) -> bool:
    """Evaluate a declarative setup condition against a live LiveSync state dict."""
    if isinstance(cond, dict):
        return len(check_expectations(cond, state, has_battle_field=has_battle_field)) == 0

    expr = str(cond).strip()
    if expr == "in_overworld":
        return bool(state.get("in_overworld"))
    if expr == "in_battle":
        return bool(state.get("in_battle"))
    if expr == "not_in_battle":
        return not bool(state.get("in_battle"))
    if expr == "battle_command_ready":
        if not state.get("in_battle"):
            return False
        btl = state.get("battle") or {}
        if has_battle_field:
            return bool(btl.get("waiting_for_command"))
        return bool(btl.get("foes") or btl.get("mons")) or int(btl.get("turn", 0)) >= 1
    if expr == "has_party":
        return len(state.get("party") or []) >= 1
    if expr.startswith("party_count>="):
        want = int(expr.split(">=", 1)[1])
        return len(state.get("party") or []) >= want
    if expr.startswith("zone=="):
        want = int(expr.split("==", 1)[1])
        loc = state.get("location") or {}
        return loc.get("zone_id") == want
    raise ValueError(f"unknown setup condition {cond!r}")


def check_expectations(
    expect: dict[str, Any],
    state: dict[str, Any],
    *,
    has_battle_field: bool = True,
) -> list[str]:
    """Validate declarative `expect` assertions against final live game state."""
    failures: list[str] = []
    if not expect:
        return failures
    btl = state.get("battle") or {}
    loc = state.get("location") or {}
    party = state.get("party") or []

    if "in_overworld" in expect and bool(state.get("in_overworld")) != bool(expect["in_overworld"]):
        failures.append(f"expected in_overworld={expect['in_overworld']}, got {state.get('in_overworld')}")
    if "has_active_event" in expect and bool(state.get("has_active_event")) != bool(expect["has_active_event"]):
        failures.append(f"expected has_active_event={expect['has_active_event']}, got {state.get('has_active_event')}")
    if "in_battle" in expect and bool(state.get("in_battle")) != bool(expect["in_battle"]):
        failures.append(f"expected in_battle={expect['in_battle']}, got {state.get('in_battle')}")
    if "waiting_for_command" in expect and has_battle_field:
        if bool(btl.get("waiting_for_command")) != bool(expect["waiting_for_command"]):
            failures.append(
                f"expected waiting_for_command={expect['waiting_for_command']}, got {btl.get('waiting_for_command')}"
            )
    if "battle_style" in expect:
        want_style = str(expect["battle_style"]).lower()
        got_style = str(btl.get("style") or "").lower()
        if got_style != want_style:
            failures.append(f"expected battle_style={want_style!r}, got {got_style!r}")
    if "min_foes" in expect:
        foes = btl.get("foes")
        if foes is None:
            mons = btl.get("mons") or {}
            foe_count = max(0, len(mons) // 2) if isinstance(mons, dict) else 0
        else:
            foe_count = len(foes)
        if foe_count < int(expect["min_foes"]):
            failures.append(f"expected at least {expect['min_foes']} foe(s), got {foe_count}")
    if "min_party_count" in expect:
        if len(party) < int(expect["min_party_count"]):
            failures.append(f"expected party count >= {expect['min_party_count']}, got {len(party)}")
    if "party_slot0_species" in expect:
        want_sp = int(expect["party_slot0_species"])
        got_sp = int(party[0].get("species", 0)) if party else 0
        if got_sp != want_sp:
            failures.append(f"expected party[0].species=={want_sp}, got {got_sp}")
    if "zone_id" in expect:
        want_z = int(expect["zone_id"])
        got_z = loc.get("zone_id")
        if got_z != want_z:
            failures.append(f"expected zone_id=={want_z}, got {got_z}")
    if "min_money" in expect:
        money = int((state.get("trainer") or {}).get("money", 0))
        if money < int(expect["min_money"]):
            failures.append(f"expected money >= {expect['min_money']}, got {money}")
    return failures


# ---------------------------------------------------------------------------
# Step Compiler & Executor
# ---------------------------------------------------------------------------

def _step_to_input_queue_items(step: dict[str, Any], *, default_zl: bool = True) -> list[dict[str, Any]] | None:
    """Convert a pure pre-recorded input step into `input.queue` wire items, or None."""
    zl = bool(step.get("zl", default_zl))
    if "wait" in step:
        return [{"frames": max(1, int(step["wait"])), "zl": zl}]
    if "tap" in step and "advance_until" not in step:
        repeat = max(1, int(step.get("repeat", 1)))
        base: dict[str, Any] = {
            "buttons": str(step["tap"]),
            "frames": max(1, int(step.get("frames", 6))),
            "gap": max(0, int(step.get("gap", 18))),
            "zl": zl,
        }
        return [dict(base) for _ in range(repeat)]
    if "hold" in step and "advance_until" not in step:
        return [{
            "buttons": str(step["hold"]),
            "frames": max(1, int(step.get("frames", 30))),
            "gap": max(0, int(step.get("gap", 0))),
            "zl": zl,
        }]
    if "touch" in step and "advance_until" not in step:
        xy = step["touch"]
        repeat = max(1, int(step.get("repeat", 1)))
        base = {
            "touch": [int(xy[0]), int(xy[1])],
            "frames": max(1, int(step.get("frames", 6))),
            "gap": max(0, int(step.get("gap", 20))),
            "zl": zl,
        }
        return [dict(base) for _ in range(repeat)]
    return None


def _needs_party_for_cond(cond: Any) -> bool:
    if isinstance(cond, str):
        return cond == "has_party" or cond.startswith("party_count")
    if isinstance(cond, dict):
        return any(k.startswith("party") or k == "min_party_count" for k in cond)
    return False


def _execute_step_list(
    client: testbed_client.TestbedClient,
    steps: list[dict[str, Any]],
    *,
    params: dict[str, Any],
    out_dir: Path | None,
    shots: list[dict[str, Any]],
    has_battle_field: bool,
    default_zl: bool = True,
    timeout_scale: float = 1.0,
) -> None:
    pending_inputs: list[dict[str, Any]] = []

    def flush_inputs() -> None:
        nonlocal pending_inputs
        if pending_inputs:
            client.input_queue(pending_inputs, wait_done=True, timeout=120.0 * timeout_scale)
            pending_inputs = []

    for raw_step in steps:
        step = _render_templates(raw_step, params)
        qitems = _step_to_input_queue_items(step, default_zl=default_zl)
        if qitems is not None:
            pending_inputs.extend(qitems)
            continue

        flush_inputs()

        if "macro" in step:
            client.input_macro(
                str(step["macro"]),
                zl=bool(step.get("zl", default_zl)),
                wait_done=True,
                timeout=120.0 * timeout_scale,
            )
        elif "repeat" in step and "steps" in step:
            for _ in range(max(0, int(step["repeat"]))):
                _execute_step_list(
                    client,
                    step["steps"],
                    params=params,
                    out_dir=out_dir,
                    shots=shots,
                    has_battle_field=has_battle_field,
                    default_zl=default_zl,
                    timeout_scale=timeout_scale,
                )
        elif "switch" in step:
            pname = str(step["switch"])
            val = str(params.get(pname, ""))
            cases = step.get("cases") or {}
            branch = cases.get(val, step.get("default"))
            if branch is None:
                raise ValueError(f"switch on param {pname!r} has no case for {val!r}")
            _execute_step_list(
                client,
                branch,
                params=params,
                out_dir=out_dir,
                shots=shots,
                has_battle_field=has_battle_field,
                default_zl=default_zl,
                timeout_scale=timeout_scale,
            )
        elif "speed" in step:
            client.set_speed(fast_forward=bool(step["speed"]))
        elif "wait_until" in step:
            cond = step["wait_until"]
            need_party = _needs_party_for_cond(cond)
            timeout = float(step.get("timeout", 30.0)) * timeout_scale
            client.wait_until(
                lambda st: evaluate_condition(cond, st, has_battle_field=has_battle_field),
                timeout=timeout,
                include_party=need_party,
            )
        elif "advance_until" in step:
            cond = step["advance_until"]
            need_party = _needs_party_for_cond(cond)
            max_rounds = int(step.get("max_rounds", 120))
            timeout = float(step.get("timeout", 45.0)) * timeout_scale
            deadline = time.monotonic() + timeout
            matched = False
            step_zl = bool(step.get("zl", default_zl))
            sub_steps: list[dict[str, Any]]
            if "steps" in step:
                sub_steps = list(step["steps"])
            elif "macro" in step:
                sub_steps = [{"macro": step["macro"], "zl": step_zl}]
            elif "tap" in step:
                sub_steps = [{
                    "tap": step["tap"],
                    "frames": int(step.get("frames", 6)),
                    "gap": int(step.get("gap", 22)),
                    "repeat": int(step.get("repeat", 1)),
                    "zl": step_zl,
                }]
            elif "hold" in step:
                sub_steps = [{
                    "hold": step["hold"],
                    "frames": int(step.get("frames", 24)),
                    "gap": int(step.get("gap", 6)),
                    "zl": step_zl,
                }]
            elif "touch" in step:
                sub_steps = [{
                    "touch": step["touch"],
                    "frames": int(step.get("frames", 6)),
                    "gap": int(step.get("gap", 22)),
                    "repeat": int(step.get("repeat", 1)),
                    "zl": step_zl,
                }]
            else:
                sub_steps = [{"wait": int(step.get("poll_frames", 20)), "zl": step_zl}]

            for _ in range(max_rounds):
                try:
                    st = client.state(include_bag=False, include_party=need_party, include_battle=True)
                    if evaluate_condition(cond, st, has_battle_field=has_battle_field):
                        matched = True
                        break
                except testbed_client.TestbedError as exc:
                    msg = str(exc)
                    if "not ready" not in msg and "timeout waiting for game thread" not in msg:
                        raise
                if time.monotonic() >= deadline:
                    break
                _execute_step_list(
                    client,
                    sub_steps,
                    params=params,
                    out_dir=None,
                    shots=shots,
                    has_battle_field=has_battle_field,
                    default_zl=step_zl,
                    timeout_scale=timeout_scale,
                )
            if not matched:
                st = client.state(include_bag=False, include_party=need_party, include_battle=True)
                matched = evaluate_condition(cond, st, has_battle_field=has_battle_field)
            if not matched:
                if out_dir is not None:
                    try:
                        shots.append(client.screenshot(out_dir / "timeout.png", label="timeout"))
                    except Exception:
                        pass
                raise TimeoutError(
                    f"advance_until({cond!r}) did not match within {max_rounds} rounds / {timeout:.1f}s "
                    f"(last: in_overworld={st.get('in_overworld')}, in_battle={st.get('in_battle')}, "
                    f"event={st.get('has_active_event')}, loc={st.get('location')}, party={len(st.get('party') or [])})"
                )
            settle = int(step.get("settle_frames", 0))
            if settle > 0:
                client.input_queue([{"frames": settle, "zl": bool(step.get("zl", default_zl))}], wait_done=True)
        elif "rpc" in step:
            req_cap = step.get("require_capability")
            optional = bool(step.get("optional", False))
            if req_cap:
                if not client.has_capability(str(req_cap)):
                    if optional:
                        continue
                    client.require_capability(str(req_cap))
            client.rpc(str(step["rpc"]), dict(step.get("params") or {}))
        elif "shot" in step:
            if out_dir is not None:
                lbl = testbed.validate_slug(str(step["shot"]))
                shots.append(client.screenshot(out_dir / f"{lbl}.png", label=lbl))
        elif "savestate_save" in step:
            if client.has_capability("savestate"):
                client.savestate_save(str(step["savestate_save"]))
        else:
            raise ValueError(f"unsupported setup step: {step!r}")

    flush_inputs()


def run_setup(
    client: testbed_client.TestbedClient,
    setup_or_name: str | dict[str, Any],
    *,
    params: dict[str, Any] | None = None,
    out_dir: Path | None = None,
    save_savestate: str | None = None,
    fast_forward: bool | None = None,
    timeout_scale: float = 1.0,
    setups_path: Path = SETUPS_PATH,
) -> dict[str, Any]:
    """Execute a pre-recorded setup recipe on an already-connected TestbedClient.

    Defaults to 4x fast-forward (`zl=True` + `speed.set fast_forward=True`) unless
    overridden by `fast_forward=False` or `"fast_forward": false` in the recipe.
    """
    if isinstance(setup_or_name, str):
        canonical, spec = get_setup(setup_or_name, path=setups_path)
    else:
        canonical = str(setup_or_name.get("name", "custom"))
        spec = setup_or_name

    plat = client.platform
    plats = tuple(spec.get("platforms", ("nds", "3ds")))
    if plat in testbed.PLATFORMS and plat not in plats:
        raise ValueError(f"setup {canonical!r} supports platforms {list(plats)}, not {plat!r}")

    resolved_params = resolve_setup_params(spec, params)
    sbp = spec.get("steps_by_platform") or {}
    steps = sbp.get(plat, spec.get("steps"))
    if steps is None:
        raise ValueError(f"setup {canonical!r} defines no steps for platform {plat!r}")

    if out_dir is not None:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

    use_ff = bool(spec.get("fast_forward", True)) if fast_forward is None else bool(fast_forward)
    if client.has_capability("frame_control"):
        client.set_speed(fast_forward=use_ff)

    t0 = time.monotonic()
    shots: list[dict[str, Any]] = []
    has_battle_field = client.has_capability("battle_field")

    _execute_step_list(
        client,
        steps,
        params=resolved_params,
        out_dir=out_dir,
        shots=shots,
        has_battle_field=has_battle_field,
        default_zl=use_ff,
        timeout_scale=timeout_scale,
    )

    if save_savestate and client.has_capability("savestate"):
        client.savestate_save(save_savestate)

    final_state = client.state(include_bag=True, include_party=True, include_battle=True)
    expect = _render_templates(spec.get("expect") or {}, resolved_params)
    # Allow per-platform expectation overrides
    expect_by_plat = (spec.get("expect_by_platform") or {}).get(plat)
    if expect_by_plat:
        expect = {**expect, **_render_templates(expect_by_plat, resolved_params)}
    failures = check_expectations(expect, final_state, has_battle_field=has_battle_field)

    if out_dir is not None:
        shots.append(client.screenshot(out_dir / "ready.png", label="ready"))
    sheet_path = None
    if out_dir is not None and shots:
        sheet = testbed.build_contact_sheet(shots, out_dir / "setup_sheet.png", cols=3)
        sheet_path = str(sheet) if sheet else None

    return {
        "setup": canonical,
        "platform": plat,
        "params": resolved_params,
        "passed": len(failures) == 0,
        "failures": failures,
        "elapsed_sec": round(time.monotonic() - t0, 2),
        "frame": final_state.get("frame"),
        "in_overworld": final_state.get("in_overworld"),
        "in_battle": final_state.get("in_battle"),
        "location": final_state.get("location"),
        "party_count": len(final_state.get("party") or []),
        "battle": final_state.get("battle"),
        "shots": shots,
        "sheet": sheet_path,
        "state": final_state,
    }


@contextmanager
def open_setup_session(
    setup_name: str,
    *,
    platform: str = "3ds",
    params: dict[str, Any] | None = None,
    save_override: str | None = None,
    variant: str = "vol2",
    rom: str | None = None,
    target: str = "boundless-b2-debug",
    port: int | None = None,
    fast_forward: bool = True,
    window_mode: str = "hidden",
    out_dir: Path | None = None,
    save_savestate: str | None = None,
    timeout: float = 45.0,
    setups_path: Path = SETUPS_PATH,
) -> Iterator[tuple[testbed_client.TestbedClient, dict[str, Any]]]:
    """Boot an isolated NDS or 3DS session, run a pre-recorded setup, and yield `(client, report)`."""
    canonical, spec = get_setup(setup_name, path=setups_path)
    save = save_override or str(spec["save"])
    boot_by_plat = spec.get("boot_by_platform") or {}
    boot = str(boot_by_plat.get(platform, spec.get("boot", "continue")))

    sess = testbed_client.TestbedSession(
        platform=platform,
        save=save,
        variant=variant,
        rom=rom,
        target=target,
        port=port,
        boot=boot,
        fast_forward=fast_forward,
        window_mode=window_mode,
        timeout=timeout,
    )
    cl = sess.start()
    try:
        report = run_setup(
            cl,
            canonical,
            params=params,
            out_dir=out_dir,
            save_savestate=save_savestate,
            fast_forward=fast_forward,
            setups_path=setups_path,
        )
        yield cl, report
    finally:
        sess.stop()
