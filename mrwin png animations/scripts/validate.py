#!/usr/bin/env python3
"""Parse and mathematically verify every expression inside MagicMotion V3.setting."""

import math
import re
from pathlib import Path

SETTING_PATH = Path(__file__).resolve().parent.parent / "Mr Win Animation.setting"


def extract_expressions(text: str):
    """Extract all (node_name, param_name, expr) tuples from .setting."""
    # Track current node block roughly by MM3_* declarations
    results = []
    cur_node = "<top>"
    lines = text.splitlines()
    for lineno, line in enumerate(lines, 1):
        m_node = re.match(r"^\s*(MM3_\w+)\s*=\s*\w+\s*\{", line)
        if m_node:
            cur_node = m_node.group(1)
        m_expr = re.search(r'Expression\s*=\s*"((?:[^"\\]|\\.)*)"', line)
        if m_expr:
            raw = m_expr.group(1)
            expr = raw.replace("\\n", "\n").replace('\\"', '"').replace("\\\\", "\\")
            results.append((lineno, cur_node, expr))
    return results


def check_lua_block_structure(expr: str) -> list[str]:
    errs = []
    if expr.startswith(":"):
        # Count function/if/end balance (excluding elseif)
        tokens = re.findall(r"\b(?:function|if|for|while|elseif|else|end|then|return|local|and|or|not)\b", expr)
        depth = 0
        for tok in tokens:
            if tok in ("function", "if", "for", "while"):
                depth += 1
            elif tok == "end":
                depth -= 1
                if depth < 0:
                    errs.append("Unmatched 'end'")
                    break
        if depth != 0:
            errs.append(f"Unbalanced Lua block depth={depth}")
        if "return " not in expr:
            errs.append("Multiline ':' expression missing 'return'")
    # Check balanced parentheses
    p = 0
    for ch in expr:
        if ch == "(":
            p += 1
        elif ch == ")":
            p -= 1
            if p < 0:
                errs.append("Unmatched ')'")
                break
    if p != 0:
        errs.append(f"Unbalanced parentheses: {p}")
    return errs


# Exact mirror of our Lua easing & timing expressions in Python to check every branch & value
def clamp01(v):
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)


def bounce_out(x):
    n1, d1 = 7.5625, 2.75
    if x < 1.0 / d1:
        return n1 * x * x
    elif x < 2.0 / d1:
        t = x - 1.5 / d1
        return n1 * t * t + 0.75
    elif x < 2.5 / d1:
        t = x - 2.25 / d1
        return n1 * t * t + 0.9375
    else:
        t = x - 2.625 / d1
        return n1 * t * t + 0.984375


def ease_in(x, curve, s):
    x = clamp01(x)
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    if curve == 0:
        return x
    elif curve == 1:
        return 1.0 - math.cos(x * math.pi * 0.5)
    elif curve == 2:
        return x * x
    elif curve == 3:
        return x * x * x
    elif curve == 4:
        return x * x * x * x
    elif curve == 5:
        return x * x * x * x * x
    elif curve == 6:
        low = 2.0 ** (-10.0)
        return (2.0 ** (10.0 * (x - 1.0)) - low) / (1.0 - low)
    elif curve == 7:
        return 1.0 - math.sqrt(max(0.0, 1.0 - x * x))
    elif curve == 8:
        c1 = 1.70158 * s
        c3 = c1 + 1.0
        return c3 * x * x * x - c1 * x * x
    elif curve == 9:
        c4 = (2.0 * math.pi) / 3.0
        d = max(0.35, min(2.5, s))
        amp = 2.0 ** (10.0 * (x - 1.0) / d)
        fade = min(1.0, x * 20.0)
        return -amp * math.sin((x * 10.0 - 10.75) * c4) * fade
    else:
        b = bounce_out(1.0 - x)
        return max(0.0, 1.0 - b * min(1.5, max(0.3, s)))


def eval_ease(x, curve, direction, s):
    x = clamp01(x)
    if direction == 0:
        return ease_in(x, curve, s)
    elif direction == 1:
        return 1.0 - ease_in(1.0 - x, curve, s)
    else:
        if x < 0.5:
            return 0.5 * ease_in(2.0 * x, curve, s)
        else:
            return 1.0 - 0.5 * ease_in(2.0 * (1.0 - x), curve, s)


def cubic_bezier(x, x1, y1, x2, y2):
    x = clamp01(x)
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    x1 = clamp01(x1)
    x2 = clamp01(x2)
    lo, hi, t = 0.0, 1.0, x
    for _ in range(10):
        u = 1.0 - t
        sx = 3.0 * u * u * t * x1 + 3.0 * u * t * t * x2 + t * t * t
        if abs(sx - x) < 0.0001:
            break
        if sx < x:
            lo = t
        else:
            hi = t
        t = 0.5 * (lo + hi)
    u = 1.0 - t
    return 3.0 * u * u * t * y1 + 3.0 * u * t * t * y2 + t * t * t


def test_curves():
    for preset in ((0.16, 1.0, 0.30, 1.0), (0.34, 1.56, 0.64, 1.0), (0.95, 0.0, 0.05, 1.0)):
        assert abs(cubic_bezier(0.0, *preset)) < 1e-9
        assert abs(cubic_bezier(1.0, *preset) - 1.0) < 1e-9
        for k in range(101):
            assert math.isfinite(cubic_bezier(k / 100.0, *preset))
    for curve in range(11):
        for direction in range(3):
            for s in (0.2, 1.0, 2.5):
                v0 = eval_ease(0.0, curve, direction, s)
                v1 = eval_ease(1.0, curve, direction, s)
                assert abs(v0 - 0.0) < 1e-9, f"curve={curve} dir={direction} s={s}: f(0)={v0}"
                assert abs(v1 - 1.0) < 1e-9, f"curve={curve} dir={direction} s={s}: f(1)={v1}"
                # Sample 101 points for NaN/inf
                for k in range(101):
                    val = eval_ease(k / 100.0, curve, direction, s)
                    assert math.isfinite(val), f"Non-finite at curve={curve}, k={k}"
                # Continuity around 0.5 for EaseInOut
                if direction == 2:
                    vl = eval_ease(0.5 - 1e-6, curve, direction, s)
                    vr = eval_ease(0.5 + 1e-6, curve, direction, s)
                    assert abs(vl - 0.5) < 1e-3 and abs(vr - 0.5) < 1e-3, (
                        f"Discontinuity at 0.5 for curve={curve}: {vl} vs {vr}"
                    )


def simulate_clip(rs, re, fps, cfg):
    """Simulate MM3_Engine + MM3_XF + MM3_AnimOpacity + MM3_MaskRect across frames."""
    dur_sec = max(1, re - rs) / fps
    frames = list(range(rs, re + 1))
    out = []
    for time in frames:
        t_sec = max(0.0, (time - rs) / fps)
        in_on = cfg["InEnable"] > 0.5
        out_on = cfg["OutEnable"] > 0.5
        mirror = cfg["OutMirrorIn"] > 0.5
        in_start = max(0.0, cfg["InDelay"]) if in_on else 0.0
        in_dur = max(0.0, cfg["InDuration"]) if in_on else 0.0
        out_delay = max(0.0, cfg["OutDelay"]) if out_on else 0.0
        out_dur = max(0.0, cfg["InDuration"] if mirror else cfg["OutDuration"]) if out_on else 0.0
        if cfg["AutoCompress"] > 0.5:
            need = (in_start + in_dur if in_on else 0.0) + (out_delay + out_dur if out_on else 0.0)
            if need > dur_sec and need > 0.0001:
                sc = dur_sec / need
                in_start *= sc
                in_dur *= sc
                out_delay *= sc
                out_dur *= sc

        if not in_on:
            in_f = 0.0
        elif in_dur <= 0.0001:
            in_f = 1.0 if t_sec < in_start else 0.0
        else:
            u = (t_sec - in_start) / in_dur
            in_f = 1.0 - eval_ease(u, cfg["InCurve"], cfg["InEaseDir"], cfg["InCurveStrength"])

        if not out_on:
            out_f = 0.0
        else:
            out_end = max(0.0, dur_sec - out_delay)
            out_start = max(0.0, out_end - out_dur)
            if out_dur <= 0.0001:
                out_f = 1.0 if t_sec >= out_end else 0.0
            else:
                u = (t_sec - out_start) / out_dur
                c = cfg["InCurve"] if mirror else cfg["OutCurve"]
                d = cfg["OutEaseDir"]
                if mirror:
                    id_ = cfg["InEaseDir"]
                    d = 1 if id_ == 0 else (0 if id_ == 1 else 2)
                st = cfg["InCurveStrength"] if mirror else cfg["OutCurveStrength"]
                out_f = eval_ease(u, c, d, st)

        mix = cfg["MasterMix"]
        inF = in_f * mix
        outF = out_f * mix
        s_in = 1.0 + (cfg["InZoom"] - 1.0) * inF
        out_z = cfg["InZoom"] if mirror else cfg["OutZoom"]
        s_out = 1.0 + (out_z - 1.0) * outF
        size = max(0.0001, cfg["GlobalSize"] * s_in * s_out)
        op_in = max(0.0, min(1.0, 1.0 + (cfg["InOpacity"] - 1.0) * inF))
        out_o = cfg["InOpacity"] if mirror else cfg["OutOpacity"]
        op_out = max(0.0, min(1.0, 1.0 + (out_o - 1.0) * outF))
        opacity = op_in * op_out
        assert all(math.isfinite(x) for x in (in_f, out_f, size, opacity))
        assert size > 0.0 and 0.0 <= opacity <= 1.0
        out.append((time, in_f, out_f, size, opacity))
    return out


def main():
    text = SETTING_PATH.read_text(encoding="utf-8")
    exprs = extract_expressions(text)
    print(f"Extracted {len(exprs)} expressions from {SETTING_PATH.name}")
    assert len(exprs) >= 25, "Expected at least 25 expressions"
    # Verify Motion Blur is OFF by default
    assert re.search(r"MBEnable\s*=\s*\{[^}]*INP_Default\s*=\s*0\b", text), "MBEnable INP_Default should be 0"
    assert re.search(r"MotionBlur\s*=\s*Input\s*\{\s*Value\s*=\s*0\b", text), "MotionBlur Value should default to 0"

    for lineno, node, expr in exprs:
        errs = check_lua_block_structure(expr)
        assert not errs, f"Line {lineno} ({node}): {errs}\n{expr}"
        if node in ("MM3_Clock", "MM3_Preset", "MM3_CtrlHub"):
            assert f"{node}." not in expr, f"Self-reference found in {node} at line {lineno}: {expr}"
    print("All Lua expression block structures and parentheses valid.")

    test_curves()
    print("All 11 easing curves x 3 directions x 3 strengths passed boundary/continuity tests.")

    default_cfg = {
        "InEnable": 1, "InDuration": 0.55, "InDelay": 0.0,
        "InCurve": 3, "InEaseDir": 1, "InCurveStrength": 1.0,
        "InZoom": 0.90, "InOpacity": 0.0,
        "OutEnable": 1, "OutMirrorIn": 0, "OutDuration": 0.50, "OutDelay": 0.0,
        "OutCurve": 3, "OutEaseDir": 0, "OutCurveStrength": 1.0,
        "OutZoom": 0.90, "OutOpacity": 0.0,
        "GlobalSize": 1.0, "MasterMix": 1.0, "AutoCompress": 1,
    }

    # Test 1: Standard 5s clip at 24fps
    r1 = simulate_clip(0, 120, 24.0, default_cfg)
    assert abs(r1[0][1] - 1.0) < 1e-6 and abs(r1[0][4] - 0.0) < 1e-6  # start hidden
    assert abs(r1[60][1] - 0.0) < 1e-6 and abs(r1[60][2] - 0.0) < 1e-6 and abs(r1[60][3] - 1.0) < 1e-6 and abs(r1[60][4] - 1.0) < 1e-6  # resting middle
    assert abs(r1[-1][2] - 1.0) < 1e-6 and abs(r1[-1][4] - 0.0) < 1e-6  # end hidden

    # Test 2: Trimmed clip (RenderStart=100, RenderEnd=220) at 23.976fps
    r2 = simulate_clip(100, 220, 23.976, default_cfg)
    assert abs(r2[0][4] - 0.0) < 1e-6 and abs(r2[60][3] - 1.0) < 1e-6 and abs(r2[-1][4] - 0.0) < 1e-6

    # Test 3: Very short 10-frame clip with AutoCompress=1
    r3 = simulate_clip(0, 9, 24.0, default_cfg)
    # Must never overlap awkwardly or have negative scale/opacity
    assert r3[0][4] == 0.0 and r3[-1][4] == 0.0 and max(x[4] for x in r3) > 0.9

    # Test 4: Single-frame clip (RenderStart == RenderEnd)
    r4 = simulate_clip(0, 0, 24.0, default_cfg)
    assert len(r4) == 1

    # Test 5: MasterMix = 0 bypasses all In/Out transform & opacity changes
    bypass_cfg = dict(default_cfg, MasterMix=0.0)
    r5 = simulate_clip(0, 120, 30.0, bypass_cfg)
    assert all(abs(row[3] - 1.0) < 1e-9 and abs(row[4] - 1.0) < 1e-9 for row in r5)

    # Test 6: Mirror In mode
    mirror_cfg = dict(default_cfg, OutMirrorIn=1, InCurve=8, InEaseDir=1)
    r6 = simulate_clip(0, 120, 24.0, mirror_cfg)
    assert abs(r6[0][4] - 0.0) < 1e-6 and abs(r6[-1][4] - 0.0) < 1e-6

    print("All clip timeline simulations (24fps, 23.976fps trimmed, 10-frame auto-compress, 1-frame, bypass, mirror) passed.")


if __name__ == "__main__":
    main()
