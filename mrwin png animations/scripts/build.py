#!/usr/bin/env python3
"""Generator and validator for Mr. Win PNG Editor (DaVinci Resolve .drfx & .setting)."""

import json
import math
import re
import struct
import zipfile
import zlib
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent.parent
PLUGIN_NAME = "Mr Win Animation"
BUNDLE_FILE = "MrWinAnimation.drfx"
MACRO_ID = "MrWinAnimation"


def lua_str(s: str) -> str:
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{s}"'


def fmt_val(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return f"{v:.6g}"
    return lua_str(str(v))


# ---------------------------------------------------------------------------
# 104 Distinct Named PNG Animation Presets (index 1..104; 0 = Custom Manual)
# Fields:
#   name, posX, posY, zoom, aspect, angle, pitch, yaw, zmove, opacity, blur,
#   curve, easeDir, strength,
#   midOn, midStyle, midFX, midFY, midPulse, midHB, midWobble, midSpin, midPSway, midYSway, midShake
# ---------------------------------------------------------------------------
def build_presets():
    P = []

    def add(
        name,
        px=0.0, py=0.0, zoom=1.0, aspect=1.0, angle=0.0,
        pitch=0.0, yaw=0.0, zmove=0.0, opacity=0.0, blur=0.0,
        curve=3, ease=1, strength=1.0,
        mid=0, mstyle=0, mfx=0.0, mfy=0.0, mpulse=0.0, mhb=0,
        mwob=0.0, mspin=0.0, mps=0.0, mys=0.0, mshake=0.0,
    ):
        P.append({
            "name": name,
            "px": px, "py": py, "zoom": zoom, "aspect": aspect, "angle": angle,
            "pitch": pitch, "yaw": yaw, "zmove": zmove, "opacity": opacity, "blur": blur,
            "curve": curve, "ease": ease, "strength": strength,
            "mid": mid, "mstyle": mstyle, "mfx": mfx, "mfy": mfy,
            "mpulse": mpulse, "mhb": mhb, "mwob": mwob, "mspin": mspin,
            "mps": mps, "mys": mys, "mshake": mshake,
        })

    # 1..16: Directional Slides & Whips (Left, Right, Top, Bottom, Diagonals)
    add("Slide: Smooth From Left", px=-0.85, opacity=0.0, curve=3, ease=1)
    add("Slide: Smooth From Right", px=0.85, opacity=0.0, curve=3, ease=1)
    add("Slide: Smooth From Top", py=0.85, opacity=0.0, curve=3, ease=1)
    add("Slide: Smooth From Bottom", py=-0.85, opacity=0.0, curve=3, ease=1)
    add("Slide: Whip From Left (Blur)", px=-1.25, opacity=0.3, blur=18.0, curve=6, ease=1)
    add("Slide: Whip From Right (Blur)", px=1.25, opacity=0.3, blur=18.0, curve=6, ease=1)
    add("Slide: Whip From Top (Blur)", py=1.25, opacity=0.3, blur=18.0, curve=6, ease=1)
    add("Slide: Whip From Bottom (Blur)", py=-1.25, opacity=0.3, blur=18.0, curve=6, ease=1)
    add("Slide: Overshoot Left", px=-0.75, opacity=0.0, curve=8, ease=1, strength=1.2)
    add("Slide: Overshoot Right", px=0.75, opacity=0.0, curve=8, ease=1, strength=1.2)
    add("Slide: Bounce Drop Top", py=0.95, opacity=1.0, curve=10, ease=1, strength=1.0)
    add("Slide: Elastic Bottom Rise", py=-0.75, opacity=0.0, curve=9, ease=1, strength=1.0)
    add("Slide: Diagonal Top-Left", px=-0.75, py=0.65, zoom=0.85, opacity=0.0, curve=4, ease=1)
    add("Slide: Diagonal Top-Right", px=0.75, py=0.65, zoom=0.85, opacity=0.0, curve=4, ease=1)
    add("Slide: Diagonal Bottom-Left", px=-0.75, py=-0.65, zoom=0.85, opacity=0.0, curve=4, ease=1)
    add("Slide: Diagonal Bottom-Right", px=0.75, py=-0.65, zoom=0.85, opacity=0.0, curve=4, ease=1)

    # 17..30: Zoom & Pop Entrances
    add("Zoom: Bounce Pop In", zoom=0.05, opacity=0.0, curve=10, ease=1, strength=1.0)
    add("Zoom: Elastic Spring Pop", zoom=0.15, opacity=0.0, curve=9, ease=1, strength=1.1)
    add("Zoom: Back Overshoot Pop", zoom=0.35, opacity=0.0, curve=8, ease=1, strength=1.4)
    add("Zoom: Macro Punch In", zoom=2.2, opacity=0.0, blur=10.0, curve=5, ease=1)
    add("Zoom: Micro Emerge", zoom=0.1, opacity=0.0, curve=4, ease=1)
    add("Zoom: Drop-In Slam", zoom=2.6, opacity=0.0, blur=14.0, curve=6, ease=1)
    add("Zoom: Squash & Stretch Pop", zoom=0.25, aspect=1.75, opacity=0.0, curve=8, ease=1, strength=1.3)
    add("Zoom: Vertical Stretch Pop", zoom=0.3, aspect=0.45, opacity=0.0, curve=9, ease=1, strength=1.0)
    add("Zoom: Horizontal Wipe Stretch", zoom=0.6, aspect=2.4, opacity=0.0, curve=4, ease=1)
    add("Zoom: Gentle Fade Zoom", zoom=0.88, opacity=0.0, curve=1, ease=1)
    add("Zoom: Telephoto Pull Back", zoom=1.45, opacity=0.0, curve=3, ease=1)
    add("Zoom: Snappy Sticker Pop", zoom=0.4, opacity=0.0, curve=8, ease=1, strength=1.8)
    add("Zoom: Soft Focus Emerge", zoom=0.75, opacity=0.0, blur=24.0, curve=2, ease=1)
    add("Zoom: Sub-Zero Expand", zoom=0.02, opacity=1.0, curve=6, ease=1)

    # 31..46: Combined Spin + Zoom
    add("Spin+Zoom: CW 360 + Zoom In", zoom=0.1, angle=-360.0, opacity=0.0, curve=4, ease=1)
    add("Spin+Zoom: CCW 360 + Zoom In", zoom=0.1, angle=360.0, opacity=0.0, curve=4, ease=1)
    add("Spin+Zoom: Double 720 Vortex", zoom=0.05, angle=-720.0, opacity=0.0, blur=12.0, curve=5, ease=1)
    add("Spin+Zoom: Pull-Out Spin CCW", zoom=2.1, angle=540.0, opacity=0.0, blur=10.0, curve=4, ease=1)
    add("Spin+Zoom: Spiral From Left", px=-0.85, zoom=0.25, angle=-180.0, opacity=0.0, curve=4, ease=1)
    add("Spin+Zoom: Spiral From Right", px=0.85, zoom=0.25, angle=180.0, opacity=0.0, curve=4, ease=1)
    add("Spin+Zoom: Spiral Drop Top", py=0.85, zoom=0.35, angle=-120.0, opacity=0.0, curve=4, ease=1)
    add("Spin+Zoom: Tornado Rise Bottom", py=-0.9, zoom=0.2, angle=360.0, opacity=0.0, curve=5, ease=1)
    add("Spin+Zoom: Quarter-Turn Snap", zoom=0.55, angle=-90.0, opacity=0.0, curve=8, ease=1, strength=1.3)
    add("Spin+Zoom: Half-Flip Zoom", zoom=0.3, angle=180.0, opacity=0.0, curve=6, ease=1)
    add("Spin+Zoom: Elastic Spin Pop", zoom=0.45, angle=-45.0, opacity=0.0, curve=9, ease=1, strength=1.1)
    add("Spin+Zoom: Bounce Spin In", zoom=0.35, angle=-90.0, opacity=0.0, curve=10, ease=1, strength=1.0)
    add("Spin+Zoom: Tilt-Whip Left", px=-1.0, zoom=0.7, angle=-25.0, blur=16.0, opacity=0.0, curve=6, ease=1)
    add("Spin+Zoom: Pendulum Swing Zoom", zoom=0.65, angle=35.0, opacity=0.0, curve=9, ease=1, strength=1.0)
    add("Spin+Zoom: Clockwise Rush", zoom=1.65, angle=-180.0, opacity=0.0, blur=8.0, curve=5, ease=1)
    add("Spin+Zoom: Counter-Rush", zoom=1.65, angle=180.0, opacity=0.0, blur=8.0, curve=5, ease=1)

    # 47..60: Stylish Spins & Tilts
    add("Spin: Smooth 360 CW", angle=-360.0, opacity=0.0, curve=3, ease=1)
    add("Spin: Smooth 360 CCW", angle=360.0, opacity=0.0, curve=3, ease=1)
    add("Spin: Fast 720 Whip", angle=-720.0, blur=14.0, opacity=0.2, curve=6, ease=1)
    add("Spin: Quarter Tilt Left", angle=-22.0, opacity=0.0, curve=8, ease=1, strength=1.2)
    add("Spin: Quarter Tilt Right", angle=22.0, opacity=0.0, curve=8, ease=1, strength=1.2)
    add("Spin: Pendulum Swing", angle=42.0, opacity=0.0, curve=9, ease=1, strength=1.2)
    add("Spin: Windup Back 180", angle=-180.0, opacity=0.0, curve=8, ease=1, strength=1.5)
    add("Spin: Snap 90 CW", angle=-90.0, opacity=0.0, curve=5, ease=1)
    add("Spin: Snap 90 CCW", angle=90.0, opacity=0.0, curve=5, ease=1)
    add("Spin: Gentle Dutch Tilt", angle=-12.0, zoom=0.92, opacity=0.0, curve=2, ease=1)
    add("Spin: Corner Hinge Drop", py=0.45, angle=-45.0, opacity=0.0, curve=10, ease=1, strength=1.0)
    add("Spin: Roll-In From Left", px=-1.0, angle=-360.0, opacity=0.0, curve=3, ease=1)
    add("Spin: Roll-In From Right", px=1.0, angle=360.0, opacity=0.0, curve=3, ease=1)
    add("Spin: Elastic Wobble Settle", angle=28.0, zoom=0.8, opacity=0.0, curve=9, ease=1, strength=1.3)

    # 61..80: Kinetic Swings, Whips, Elastic Reveals & Corner Pops (2D)
    add("Kinetic: Swing In From Left", px=-0.75, angle=-35.0, zoom=0.85, curve=9, ease=1, strength=1.1)
    add("Kinetic: Swing In From Right", px=0.75, angle=35.0, zoom=0.85, curve=9, ease=1, strength=1.1)
    add("Kinetic: Drop & Squash", py=0.85, aspect=0.55, curve=10, ease=1, strength=1.1)
    add("Kinetic: Rise & Stretch", py=-0.85, aspect=1.65, curve=8, ease=1, strength=1.2)
    add("Kinetic: Whip Zoom Left", px=-1.15, zoom=1.45, blur=16.0, curve=6, ease=1)
    add("Kinetic: Whip Zoom Right", px=1.15, zoom=1.45, blur=16.0, curve=6, ease=1)
    add("Kinetic: Whip Zoom Top", py=1.15, zoom=1.45, blur=16.0, curve=6, ease=1)
    add("Kinetic: Whip Zoom Bottom", py=-1.15, zoom=1.45, blur=16.0, curve=6, ease=1)
    add("Kinetic: Snap Pop + Tilt CW", zoom=0.2, angle=-15.0, curve=8, ease=1, strength=1.5)
    add("Kinetic: Snap Pop + Tilt CCW", zoom=0.2, angle=15.0, curve=8, ease=1, strength=1.5)
    add("Kinetic: Blur Punch Out", zoom=1.85, blur=20.0, curve=5, ease=1)
    add("Kinetic: Smooth Blur Drift", px=-0.25, zoom=0.92, blur=18.0, curve=2, ease=1)
    add("Kinetic: Elastic Corner Drop", px=-0.35, py=0.35, angle=-25.0, zoom=0.7, curve=9, ease=1, strength=1.2)
    add("Kinetic: Bounce Corner Rise", px=0.35, py=-0.35, angle=25.0, zoom=0.7, curve=10, ease=1, strength=1.0)
    add("Kinetic: Fast Squash Snap", zoom=0.5, aspect=2.1, curve=6, ease=1)
    add("Kinetic: Fast Stretch Snap", zoom=0.5, aspect=0.45, curve=6, ease=1)
    add("Kinetic: Spiral Pull-Back CW", zoom=1.6, angle=-90.0, curve=4, ease=1)
    add("Kinetic: Spiral Pull-Back CCW", zoom=1.6, angle=90.0, curve=4, ease=1)
    add("Kinetic: Gentle Float Rise", py=-0.2, zoom=0.95, curve=1, ease=1)
    add("Kinetic: Quick Micro Pop", zoom=0.78, curve=8, ease=1, strength=1.6)

    # 81..104: Kinetic + Ambient Mid Motion Combos
    add("Combo: Float Hover + Fade", py=-0.08, zoom=0.92, opacity=0.0, curve=2, ease=1, mid=1, mstyle=0, mfx=0.012, mfy=0.022)
    add("Combo: Figure-8 Drift + Pop", zoom=0.5, opacity=0.0, curve=8, ease=1, mid=1, mstyle=1, mfx=0.025, mfy=0.02)
    add("Combo: Circular Orbit + Pop", zoom=0.35, opacity=0.0, curve=4, ease=1, mid=1, mstyle=2, mfx=0.02, mfy=0.02)
    add("Combo: Organic Float + Blur", zoom=0.85, blur=20.0, opacity=0.0, curve=1, ease=1, mid=1, mstyle=3, mfx=0.018, mfy=0.018)
    add("Combo: Heartbeat Pulse + Pop", zoom=0.4, opacity=0.0, curve=8, ease=1, mid=1, mpulse=0.14, mhb=1)
    add("Combo: Breathing Logo + Fade", zoom=0.9, opacity=0.0, curve=1, ease=1, mid=1, mpulse=0.08)
    add("Combo: Handheld Shake + Slam", zoom=2.1, blur=10.0, opacity=0.0, curve=6, ease=1, mid=1, mshake=0.025)
    add("Combo: Micro-Shake + Whip Left", px=-1.1, blur=16.0, opacity=0.0, curve=6, ease=1, mid=1, mshake=0.014)
    add("Combo: Tilt Sway + Pop", angle=-25.0, zoom=0.75, curve=4, ease=1, mid=1, mwob=6.0, mfy=0.015)
    add("Combo: Continuous Slow Spin", zoom=0.2, angle=-180.0, opacity=0.0, curve=4, ease=1, mid=1, mspin=35.0)
    add("Combo: Pendulum Wobble + Rise", py=-0.5, opacity=0.0, curve=3, ease=1, mid=1, mwob=7.0, mfy=0.015)
    add("Combo: Cinematic De-Focus", zoom=1.18, blur=32.0, opacity=0.0, curve=3, ease=1)
    add("Combo: Dreamy Drift Reveal", px=-0.18, blur=22.0, opacity=0.0, curve=1, ease=1, mid=1, mstyle=3, mfx=0.014, mfy=0.014)
    add("Combo: Elastic Rubber Band", zoom=0.4, aspect=1.9, opacity=0.0, curve=9, ease=1, strength=1.2)
    add("Combo: Jelly Squash Bounce", zoom=0.35, aspect=0.45, opacity=0.0, curve=9, ease=1, strength=1.3)
    add("Combo: News Ticker Left", px=-1.15, opacity=1.0, curve=5, ease=1)
    add("Combo: Lower-Third Snap Up", py=-0.35, opacity=0.0, curve=6, ease=1)
    add("Combo: Social Sticker Pop", zoom=0.1, angle=-18.0, opacity=0.0, curve=10, ease=1, strength=1.1)
    add("Combo: Badge Spin-In Bounce", zoom=0.15, angle=-180.0, opacity=0.0, curve=10, ease=1, strength=1.0)
    add("Combo: Hero Showcase + Float", zoom=0.82, angle=-12.0, curve=4, ease=1, mid=1, mwob=3.5, mfy=0.014)
    add("Combo: Turntable Spin + Orbit", angle=-180.0, zoom=0.6, curve=4, ease=1, mid=1, mspin=25.0)
    add("Combo: Elastic Tilt + Pulse", angle=-20.0, zoom=0.5, opacity=0.0, curve=9, ease=1, mid=1, mpulse=0.06)
    add("Combo: Zoom Out + Float", zoom=1.5, opacity=0.0, curve=4, ease=1, mid=1, mfy=0.018)
    add("Combo: Spin + Drift Showcase", angle=-90.0, zoom=0.65, curve=4, ease=1, mid=1, mstyle=2, mfx=0.015, mfy=0.015)

    assert len(P) == 104, f"Expected 104 presets, got {len(P)}"
    return P


PRESETS = build_presets()


def preset_table_expr(field: str, fallback_expr: str, scale_by_intensity: bool = False, min_preset_id: int = 1) -> str:
    vals = ", ".join(fmt_val(p[field]) for p in PRESETS)
    scale = " * MM3_CtrlHub.PresetIntensity" if scale_by_intensity else ""
    guard = f"if p < {min_preset_id} then return {fallback_expr} end\n" if min_preset_id > 1 else ""
    if min_preset_id > 1:
        # When preset is active (< min_preset_id), return 0 for Mid/3D-only fields
        return (
            f":\nlocal p = floor(MM3_CtrlHub.Preset + 0.5)\n"
            f"if p < 1 then return {fallback_expr} end\n"
            f"{guard}"
            f"local t = {{ {vals} }}\n"
            f"return (t[p] or 0){scale}"
        )
    return (
        f":\nlocal p = floor(MM3_CtrlHub.Preset + 0.5)\n"
        f"if p < 1 then return {fallback_expr} end\n"
        f"local t = {{ {vals} }}\n"
        f"return (t[p] ~= nil and t[p] or {fallback_expr}){scale}"
    )


def preset_sparse_expr(field: str, default_val, fallback_expr: str, scale_by_intensity: bool = False) -> str:
    """Zero-allocation if/elseif expression for sparse preset fields (aspect, strength, blur, 3D, etc.)."""
    items = [(i, p[field]) for i, p in enumerate(PRESETS, 1) if p[field] != default_val]
    scale = " * MM3_CtrlHub.PresetIntensity" if scale_by_intensity else ""
    if not items:
        return f":\nif MM3_CtrlHub.Preset > 0.5 then return {fmt_val(default_val)} end\nreturn {fallback_expr}"
    branches = " ".join(
        f"{'if' if idx == 0 else 'elseif'} p == {pid} then v = {fmt_val(val)}"
        for idx, (pid, val) in enumerate(items)
    )
    return (
        f":\nlocal p = floor(MM3_CtrlHub.Preset + 0.5)\n"
        f"if p < 1 then return {fallback_expr} end\n"
        f"local v = {fmt_val(default_val)}\n"
        f"{branches} end\n"
        f"return v{scale}"
    )


def preset_zoom_expr(field: str, fallback_expr: str) -> str:
    vals = ", ".join(fmt_val(p[field]) for p in PRESETS)
    return (
        f":\nlocal p = floor(MM3_CtrlHub.Preset + 0.5)\n"
        f"if p < 1 then return {fallback_expr} end\n"
        f"local t = {{ {vals} }}\n"
        f"local v = t[p] or 1\n"
        f"return max(0.0001, 1 + (v - 1) * MM3_CtrlHub.PresetIntensity)"
    )


# ---------------------------------------------------------------------------
# Easing Lua snippet
# ---------------------------------------------------------------------------
EASE_LUA_HELPER = """
local function clamp01(v)
  if v < 0 then return 0 elseif v > 1 then return 1 else return v end
end
local function bounceOut(x)
  local n1, d1 = 7.5625, 2.75
  if x < 1 / d1 then
    return n1 * x * x
  elseif x < 2 / d1 then
    local t = x - 1.5 / d1
    return n1 * t * t + 0.75
  elseif x < 2.5 / d1 then
    local t = x - 2.25 / d1
    return n1 * t * t + 0.9375
  else
    local t = x - 2.625 / d1
    return n1 * t * t + 0.984375
  end
end
local function easeIn(x, curve, s)
  x = clamp01(x)
  if x <= 0 then return 0 end
  if x >= 1 then return 1 end
  if curve == 0 then
    return x
  elseif curve == 1 then
    return 1 - cos(x * pi * 0.5)
  elseif curve == 2 then
    return x * x
  elseif curve == 3 then
    return x * x * x
  elseif curve == 4 then
    return x * x * x * x
  elseif curve == 5 then
    return x * x * x * x * x
  elseif curve == 6 then
    local low = 2^(-10)
    return (2^(10 * (x - 1)) - low) / (1 - low)
  elseif curve == 7 then
    return 1 - sqrt(max(0, 1 - x * x))
  elseif curve == 8 then
    local c1 = 1.70158 * s
    local c3 = c1 + 1
    return c3 * x * x * x - c1 * x * x
  elseif curve == 9 then
    local c4 = (2 * pi) / 3
    local d = max(0.35, min(2.5, s))
    local amp = 2^(10 * (x - 1) / d)
    local fade = min(1, x * 20)
    return -amp * sin((x * 10 - 10.75) * c4) * fade
  else
    local b = bounceOut(1 - x)
    return max(0, 1 - b * min(1.5, max(0.3, s)))
  end
end
local function evalEase(x, curve, dir, s)
  x = clamp01(x)
  if dir == 0 then
    return easeIn(x, curve, s)
  elseif dir == 1 then
    return 1 - easeIn(1 - x, curve, s)
  else
    if x < 0.5 then
      return 0.5 * easeIn(2 * x, curve, s)
    else
      return 1 - 0.5 * easeIn(2 * (1 - x), curve, s)
    end
  end
end
""".strip()

TIMING_HEADER_LUA = """
local fps = MM3_Clock.FPS
local rs = (comp and comp.RenderStart) or 0
local re = (comp and comp.RenderEnd) or rs
local durSec = max(1, re - rs) / fps
local tSec = max(0, (time - rs) / fps)
local hasPreset = MM3_CtrlHub.Preset > 0.5
local inOn = (MM3_CtrlHub.InEnable > 0.5) or hasPreset
local mirror = hasPreset and (MM3_CtrlHub.PresetMirrorOut > 0.5) or (MM3_CtrlHub.OutMirrorIn > 0.5)
local outOn = (MM3_CtrlHub.OutEnable > 0.5) or (hasPreset and MM3_CtrlHub.PresetMirrorOut > 0.5)
local inStart = inOn and max(0, MM3_CtrlHub.InDelay) or 0
local inDur = inOn and max(0, MM3_CtrlHub.InDuration) or 0
local outDelay = outOn and max(0, MM3_CtrlHub.OutDelay) or 0
local outDur = outOn and max(0, mirror and MM3_CtrlHub.InDuration or MM3_CtrlHub.OutDuration) or 0
if MM3_CtrlHub.AutoCompress > 0.5 then
  local need = (inOn and (inStart + inDur) or 0) + (outOn and (outDelay + outDur) or 0)
  if need > durSec and need > 0.0001 then
    local sc = durSec / need
    inStart = inStart * sc
    inDur = inDur * sc
    outDelay = outDelay * sc
    outDur = outDur * sc
  end
end
""".strip()

EXPR_CLOCK_FPS = """:
if MM3_CtrlHub.UseFrameRateOverride > 0.5 then
  return max(1, MM3_CtrlHub.CustomFPS)
elseif comp then
  local r = comp:GetPrefs("Comp.FrameFormat.Rate")
  if r and r > 0 then return r end
end
return 24
""".strip()

EXPR_IN_FACTOR = f""":
{EASE_LUA_HELPER}
{TIMING_HEADER_LUA}
if not inOn then return 0 end
if inDur <= 0.0001 then
  if tSec < inStart then return 1 else return 0 end
end
local u = (tSec - inStart) / inDur
return 1 - evalEase(u, MM3_Preset.EffCurve, MM3_Preset.EffEaseDir, MM3_Preset.EffStrength)
""".strip()

EXPR_OUT_FACTOR = f""":
{EASE_LUA_HELPER}
{TIMING_HEADER_LUA}
if not outOn then return 0 end
local outEnd = max(0, durSec - outDelay)
local outStart = max(0, outEnd - outDur)
if outDur <= 0.0001 then
  if tSec >= outEnd then return 1 else return 0 end
end
local u = (tSec - outStart) / outDur
local c = mirror and MM3_Preset.EffCurve or MM3_CtrlHub.OutCurve
local d = MM3_CtrlHub.OutEaseDir
if mirror then
  local id = MM3_Preset.EffEaseDir
  if id == 0 then d = 1 elseif id == 1 then d = 0 else d = 2 end
end
local st = mirror and MM3_Preset.EffStrength or MM3_CtrlHub.OutCurveStrength
return evalEase(u, c, d, st)
""".strip()

EXPR_MID_WEIGHT = f""":
{TIMING_HEADER_LUA}
if MM3_Preset.EffMidOn < 0.5 then return 0 end
if MM3_CtrlHub.MidWindowMode > 0.5 then return 1 end
local ramp = max(0.001, MM3_CtrlHub.MidRamp)
local inEnd = inOn and min(durSec, inStart + inDur) or 0
local outStart = outOn and max(0, durSec - outDelay - outDur) or durSec
local rInStart = max(0, inEnd - min(inDur * 0.5, ramp * 0.5))
local rOutEnd = min(durSec, outStart + min(outDur * 0.5, ramp * 0.5))
local wIn = 1
if inOn then
  local a = max(0, min(1, (tSec - rInStart) / ramp))
  wIn = a * a * (3 - 2 * a)
end
local wOut = 1
if outOn then
  local b = max(0, min(1, (rOutEnd - tSec) / ramp))
  wOut = b * b * (3 - 2 * b)
end
return min(wIn, wOut)
""".strip()

EXPR_TIME_SEC = """:
local rs = (comp and comp.RenderStart) or 0
return max(0, (time - rs) / MM3_Clock.FPS)
""".strip()

EXPR_MASK_PROGRESS = """:
local mix = MM3_CtrlHub.MasterMix
local mode = MM3_CtrlHub.MaskAnimMode
if mode < 0.5 then return 1 end
local inOpen = max(0, min(1, 1 - MM3_Engine.InFactor * mix))
local outOpen = max(0, min(1, 1 - MM3_Engine.OutFactor * mix))
if mode > 3.5 then
  return inOpen
end
return inOpen * outOpen
""".strip()

EXPR_MASK_WIDTH = """:
if MM3_CtrlHub.MaskEnable < 0.5 and MM3_CtrlHub.BorderEnable < 0.5 then return 0.85 end
local mix = MM3_CtrlHub.MasterMix
local mp = 1
local m = MM3_CtrlHub.MaskAnimMode
if m > 0.5 then
  local inOpen = max(0, min(1, 1 - MM3_Engine.InFactor * mix))
  local outOpen = max(0, min(1, 1 - MM3_Engine.OutFactor * mix))
  mp = (m > 3.5) and inOpen or (inOpen * outOpen)
end
local ws = 1
if (m > 0.5 and m < 2.5) or (m > 3.5) then
  ws = mp
end
return max(0.0001, MM3_CtrlHub.MaskWidth * ws)
""".strip()

EXPR_MASK_HEIGHT = """:
if MM3_CtrlHub.MaskEnable < 0.5 and MM3_CtrlHub.BorderEnable < 0.5 then return 0.85 end
local mix = MM3_CtrlHub.MasterMix
local mp = 1
local m = MM3_CtrlHub.MaskAnimMode
if m > 0.5 then
  local inOpen = max(0, min(1, 1 - MM3_Engine.InFactor * mix))
  local outOpen = max(0, min(1, 1 - MM3_Engine.OutFactor * mix))
  mp = (m > 3.5) and inOpen or (inOpen * outOpen)
end
local hs = 1
if (m > 0.5 and m < 1.5) or (m > 2.5) then
  hs = mp
end
return max(0.0001, MM3_CtrlHub.MaskHeight * hs)
""".strip()

EXPR_BORDER_BLEND = """:
if MM3_CtrlHub.BorderEnable < 0.5 then return 0 end
local m = MM3_CtrlHub.MaskAnimMode
if m > 0.5 then
  local mix = MM3_CtrlHub.MasterMix
  local inOpen = max(0, min(1, 1 - MM3_Engine.InFactor * mix))
  local outOpen = max(0, min(1, 1 - MM3_Engine.OutFactor * mix))
  local mp = (m > 3.5) and inOpen or (inOpen * outOpen)
  return min(1, mp * 12)
end
return 1
""".strip()

EXPR_XF_CENTER = """:
local mix = MM3_CtrlHub.MasterMix
local inF = MM3_Engine.InFactor * mix
local outF = MM3_Engine.OutFactor * mix
local mirror = (MM3_CtrlHub.Preset > 0.5) and (MM3_CtrlHub.PresetMirrorOut > 0.5) or (MM3_CtrlHub.OutMirrorIn > 0.5)
local mSign = (MM3_CtrlHub.OutMirrorInvert > 0.5) and -1 or 1
local outX = mirror and (MM3_Preset.EffPosX * mSign) or MM3_CtrlHub.OutPosX
local outY = mirror and (MM3_Preset.EffPosY * mSign) or MM3_CtrlHub.OutPosY
local dx = inF * MM3_Preset.EffPosX + outF * outX
local dy = inF * MM3_Preset.EffPosY + outF * outY
local w = MM3_Engine.MidWeight * mix
if w > 0.0001 then
  local t = MM3_Engine.TimeSec
  local om = 2 * pi * MM3_CtrlHub.MidSpeed * t
  local st = MM3_Preset.EffMidStyle
  local ax = MM3_Preset.EffMidFX
  local ay = MM3_Preset.EffMidFY
  if st < 0.5 then
    dx = dx + w * ax * sin(om * 0.7)
    dy = dy + w * ay * sin(om)
  elseif st < 1.5 then
    dx = dx + w * ax * sin(om)
    dy = dy + w * ay * sin(2 * om) * 0.5
  elseif st < 2.5 then
    dx = dx + w * ax * cos(om)
    dy = dy + w * ay * sin(om)
  else
    dx = dx + w * ax * (0.65 * sin(om) + 0.35 * sin(om * 1.73 + 1.1))
    dy = dy + w * ay * (0.65 * cos(om * 0.87 + 0.4) + 0.35 * sin(om * 2.13 + 2.3))
  end
  local sa = MM3_Preset.EffMidShake
  if sa > 0.00001 then
    local shT = t * MM3_CtrlHub.MidShakeFreq
    local sd = MM3_CtrlHub.MidShakeSeed * 13.37
    local sx = 0.5 * sin(shT * 2.1 + sd) + 0.3 * sin(shT * 4.7 + sd * 2.1) + 0.2 * sin(shT * 8.3 + sd * 3.7)
    local sy = 0.5 * cos(shT * 2.3 + sd * 1.3) + 0.3 * sin(shT * 5.1 + sd * 2.9) + 0.2 * cos(shT * 7.9 + sd * 4.1)
    dx = dx + w * sa * sx
    dy = dy + w * sa * sy
  end
end
return Point(MM3_CtrlHub.GlobalPosX + dx, MM3_CtrlHub.GlobalPosY + dy)
""".strip()

EXPR_XF_PIVOT = "Point(MM3_CtrlHub.PivotX, MM3_CtrlHub.PivotY)"

EXPR_XF_SIZE = """:
local mix = MM3_CtrlHub.MasterMix
local inF = MM3_Engine.InFactor * mix
local outF = MM3_Engine.OutFactor * mix
local mirror = (MM3_CtrlHub.Preset > 0.5) and (MM3_CtrlHub.PresetMirrorOut > 0.5) or (MM3_CtrlHub.OutMirrorIn > 0.5)
local outZ = mirror and MM3_Preset.EffZoom or MM3_CtrlHub.OutZoom
local sIn = 1 + (MM3_Preset.EffZoom - 1) * inF
local sOut = 1 + (outZ - 1) * outF
local sMid = 1
local w = MM3_Engine.MidWeight * mix
local pa = MM3_Preset.EffMidPulse
if w > 0.0001 and abs(pa) > 0.0001 then
  local t = MM3_Engine.TimeSec
  local f = MM3_CtrlHub.MidSpeed * MM3_CtrlHub.MidPulseSpeed
  local pulse = 0
  if MM3_Preset.EffMidHB > 0.5 then
    local ph = (t * f) % 1
    local b1 = 2.718281828^(-((ph - 0.14) / 0.06)^2)
    local b2 = 0.65 * 2.718281828^(-((ph - 0.30) / 0.07)^2)
    pulse = min(1, b1 + b2)
  else
    pulse = 0.5 * (1 - cos(2 * pi * f * t))
  end
  sMid = 1 + w * pa * pulse
end
return max(0.0001, MM3_CtrlHub.GlobalSize * sIn * sOut * sMid)
""".strip()

EXPR_XF_ASPECT = """:
local mix = MM3_CtrlHub.MasterMix
local inF = MM3_Engine.InFactor * mix
local outF = MM3_Engine.OutFactor * mix
local mirror = (MM3_CtrlHub.Preset > 0.5) and (MM3_CtrlHub.PresetMirrorOut > 0.5) or (MM3_CtrlHub.OutMirrorIn > 0.5)
local outA = mirror and MM3_Preset.EffAspect or MM3_CtrlHub.OutAspect
local aIn = 1 + (MM3_Preset.EffAspect - 1) * inF
local aOut = 1 + (outA - 1) * outF
return max(0.05, aIn * aOut)
""".strip()

EXPR_XF_ANGLE = """:
local mix = MM3_CtrlHub.MasterMix
local inF = MM3_Engine.InFactor * mix
local outF = MM3_Engine.OutFactor * mix
local mirror = (MM3_CtrlHub.Preset > 0.5) and (MM3_CtrlHub.PresetMirrorOut > 0.5) or (MM3_CtrlHub.OutMirrorIn > 0.5)
local mSign = (MM3_CtrlHub.OutMirrorInvert > 0.5) and -1 or 1
local outAng = mirror and (MM3_Preset.EffAngle * mSign) or MM3_CtrlHub.OutAngle
local ang = MM3_CtrlHub.GlobalAngle + inF * MM3_Preset.EffAngle + outF * outAng
local w = MM3_Engine.MidWeight * mix
local t = MM3_Engine.TimeSec
if MM3_Preset.EffMidOn > 0.5 and abs(MM3_Preset.EffMidSpin) > 0.001 then
  ang = ang + MM3_Preset.EffMidSpin * t * mix
end
if w > 0.0001 then
  local om = 2 * pi * MM3_CtrlHub.MidSpeed * t
  ang = ang + w * MM3_Preset.EffMidWobble * sin(om)
  local sr = MM3_CtrlHub.MidShakeRot
  if sr > 0.0001 then
    local shT = t * MM3_CtrlHub.MidShakeFreq
    local sd = MM3_CtrlHub.MidShakeSeed * 13.37
    local r = 0.5 * sin(shT * 1.9 + sd * 1.7) + 0.3 * cos(shT * 4.3 + sd * 2.5) + 0.2 * sin(shT * 9.1 + sd * 3.3)
    ang = ang + w * sr * r
  end
end
return ang
""".strip()

EXPR_DVE_PITCH = """:
local mix = MM3_CtrlHub.MasterMix
local inF = MM3_Engine.InFactor * mix
local outF = MM3_Engine.OutFactor * mix
local mirror = (MM3_CtrlHub.Preset > 0.5) and (MM3_CtrlHub.PresetMirrorOut > 0.5) or (MM3_CtrlHub.OutMirrorIn > 0.5)
local mSign = (MM3_CtrlHub.OutMirrorInvert > 0.5) and -1 or 1
local outP = mirror and (MM3_Preset.EffPitch * mSign) or MM3_CtrlHub.OutPitch
local v = inF * MM3_Preset.EffPitch + outF * outP + MM3_CtrlHub.SplinePitch * mix
local w = MM3_Engine.MidWeight * mix
if w > 0.0001 and abs(MM3_Preset.EffMidPSway) > 0.0001 then
  v = v + w * MM3_Preset.EffMidPSway * sin(2 * pi * MM3_CtrlHub.MidSpeed * MM3_Engine.TimeSec)
end
return v
""".strip()

EXPR_DVE_YAW = """:
local mix = MM3_CtrlHub.MasterMix
local inF = MM3_Engine.InFactor * mix
local outF = MM3_Engine.OutFactor * mix
local mirror = (MM3_CtrlHub.Preset > 0.5) and (MM3_CtrlHub.PresetMirrorOut > 0.5) or (MM3_CtrlHub.OutMirrorIn > 0.5)
local mSign = (MM3_CtrlHub.OutMirrorInvert > 0.5) and -1 or 1
local outY = mirror and (MM3_Preset.EffYaw * mSign) or MM3_CtrlHub.OutYaw
local v = inF * MM3_Preset.EffYaw + outF * outY + MM3_CtrlHub.SplineYaw * mix
local w = MM3_Engine.MidWeight * mix
if w > 0.0001 and abs(MM3_Preset.EffMidYSway) > 0.0001 then
  v = v + w * MM3_Preset.EffMidYSway * cos(2 * pi * MM3_CtrlHub.MidSpeed * MM3_Engine.TimeSec * 0.85)
end
return v
""".strip()

EXPR_DVE_ZMOVE = """:
local mix = MM3_CtrlHub.MasterMix
local inF = MM3_Engine.InFactor * mix
local outF = MM3_Engine.OutFactor * mix
local mirror = (MM3_CtrlHub.Preset > 0.5) and (MM3_CtrlHub.PresetMirrorOut > 0.5) or (MM3_CtrlHub.OutMirrorIn > 0.5)
local outZ = mirror and MM3_Preset.EffZMove or MM3_CtrlHub.OutZMove
return inF * MM3_Preset.EffZMove + outF * outZ + MM3_CtrlHub.SplineZMove * mix
""".strip()

EXPR_DVE_BLEND = """:
local active = abs(MM3_Preset.EffPitch) + abs(MM3_Preset.EffYaw) + abs(MM3_Preset.EffZMove)
  + abs(MM3_CtrlHub.OutPitch) + abs(MM3_CtrlHub.OutYaw) + abs(MM3_CtrlHub.OutZMove)
  + abs(MM3_Preset.EffMidPSway) + abs(MM3_Preset.EffMidYSway)
  + abs(MM3_CtrlHub.SplinePitch) + abs(MM3_CtrlHub.SplineYaw) + abs(MM3_CtrlHub.SplineZMove)
if active > 0.0001 then return 1 else return 0 end
""".strip()

EXPR_ANIM_BLUR = """:
local mix = MM3_CtrlHub.MasterMix
local inF = max(0, MM3_Engine.InFactor * mix)
local outF = max(0, MM3_Engine.OutFactor * mix)
local mirror = (MM3_CtrlHub.Preset > 0.5) and (MM3_CtrlHub.PresetMirrorOut > 0.5) or (MM3_CtrlHub.OutMirrorIn > 0.5)
local outB = mirror and MM3_Preset.EffBlur or MM3_CtrlHub.OutBlur
return max(0, inF * MM3_Preset.EffBlur + outF * outB)
""".strip()

EXPR_ANIM_BLUR_BLEND = """:
local mix = MM3_CtrlHub.MasterMix
local inF = max(0, MM3_Engine.InFactor * mix)
local outF = max(0, MM3_Engine.OutFactor * mix)
local mirror = (MM3_CtrlHub.Preset > 0.5) and (MM3_CtrlHub.PresetMirrorOut > 0.5) or (MM3_CtrlHub.OutMirrorIn > 0.5)
local outB = mirror and MM3_Preset.EffBlur or MM3_CtrlHub.OutBlur
local b = inF * MM3_Preset.EffBlur + outF * outB
if b > 0.001 then return 1 else return 0 end
""".strip()

EXPR_ANIM_OPACITY = """:
local mix = MM3_CtrlHub.MasterMix
local inF = MM3_Engine.InFactor * mix
local outF = MM3_Engine.OutFactor * mix
local mirror = (MM3_CtrlHub.Preset > 0.5) and (MM3_CtrlHub.PresetMirrorOut > 0.5) or (MM3_CtrlHub.OutMirrorIn > 0.5)
local outO = mirror and MM3_Preset.EffOpacity or MM3_CtrlHub.OutOpacity
local opIn = max(0, min(1, 1 + (MM3_Preset.EffOpacity - 1) * inF))
local opOut = max(0, min(1, 1 + (outO - 1) * outF))
return opIn * opOut
""".strip()

EXPR_SHADOW_OFFSET = "Point(0.5 + MM3_CtrlHub.ShadowDistance * cos(MM3_CtrlHub.ShadowAngle * pi / 180), 0.5 + MM3_CtrlHub.ShadowDistance * sin(MM3_CtrlHub.ShadowAngle * pi / 180))"


def build_controls():
    controls = []

    def add(cid, page, spec, inst_extra=None):
        s = dict(spec)
        s["ICS_ControlPage"] = page
        controls.append((cid, page, s, inst_extra or {}))

    def slider(cid, page, name, default, mn, mx, integer=False, min_allowed=None, max_allowed=None):
        s = {
            "LINKID_DataType": "Number",
            "INPID_InputControl": "SliderControl",
            "LINKS_Name": name,
            "INP_Default": default,
            "INP_MinScale": mn,
            "INP_MaxScale": mx,
            "INP_Integer": integer,
        }
        if min_allowed is not None:
            s["INP_MinAllowed"] = min_allowed
        if max_allowed is not None:
            s["INP_MaxAllowed"] = max_allowed
        add(cid, page, s, {"Default": default})

    def screw(cid, page, name, default, mn, mx):
        s = {
            "LINKID_DataType": "Number",
            "INPID_InputControl": "ScrewControl",
            "LINKS_Name": name,
            "INP_Default": default,
            "INP_MinScale": mn,
            "INP_MaxScale": mx,
            "INP_Integer": False,
        }
        add(cid, page, s, {"Default": default})

    def checkbox(cid, page, name, default):
        s = {
            "LINKID_DataType": "Number",
            "INPID_InputControl": "CheckboxControl",
            "LINKS_Name": name,
            "INP_Default": default,
            "INP_Integer": True,
        }
        add(cid, page, s, {"Default": default})

    def combo(cid, page, name, default, options):
        s = {
            "LINKID_DataType": "Number",
            "INPID_InputControl": "ComboControl",
            "LINKS_Name": name,
            "INP_Default": default,
            "INP_Integer": True,
            "_combo_items": options,
        }
        add(cid, page, s, {"Default": default})

    def section(cid, page, name, num_inputs, default_open=1):
        s = {
            "INPID_InputControl": "LabelControl",
            "LINKID_DataType": "Number",
            "INP_External": False,
            "INP_Passive": True,
            "LBLC_DropDownButton": True,
            "LBLC_NumInputs": num_inputs,
            "INP_Default": default_open,
            "LINKS_Name": name,
        }
        add(cid, page, s, {"Default": default_open})

    def color_rgba(prefix, page, label, group_id, defaults):
        channels = [("Red", 0, label), ("Green", 1, f"{label} G"), ("Blue", 2, f"{label} B")]
        if len(defaults) == 4:
            channels.append(("Alpha", 3, f"{label} A"))
        for idx, (ch_name, ch_id, ch_label) in enumerate(channels):
            cid = f"{prefix}{ch_name}"
            s = {
                "INPID_InputControl": "ColorControl",
                "LINKID_DataType": "Number",
                "INP_Default": defaults[idx],
                "INP_MinScale": 0.0,
                "INP_MaxScale": 1.0,
                "INP_MinAllowed": 0.0,
                "INP_MaxAllowed": 1.0,
                "IC_ControlGroup": group_id,
                "IC_ControlID": ch_id,
                "CLRC_ShowWheel": False,
                "LINKS_Name": ch_label,
            }
            inst = {"ControlGroup": group_id, "Default": defaults[idx]}
            if idx == 0:
                inst["Name"] = label
            add(cid, page, s, inst)

    EASING_CURVES = [
        "Linear",
        "Sine",
        "Quad",
        "Cubic",
        "Quart",
        "Quint",
        "Expo",
        "Circ",
        "Back (Overshoot)",
        "Elastic (Spring)",
        "Bounce",
    ]
    EASE_DIRS = ["Ease In", "Ease Out", "Ease In-Out"]
    PRESET_NAMES = ["000: Custom (Manual Sliders)"] + [f"{i:03d}: {p['name']}" for i, p in enumerate(PRESETS, 1)]

    # ---- PAGE: Presets (104 PNG Animation Presets + Intensity & Mirror) ----
    combo("Preset", "Presets", "Animation Preset (104)", 0, PRESET_NAMES)
    slider("PresetIntensity", "Presets", "Preset Intensity", 1.0, 0.0, 2.0, min_allowed=0.0)
    checkbox("PresetMirrorOut", "Presets", "Auto-Mirror Preset Out", 1)

    # ---- PAGE: In ----
    checkbox("InEnable", "In", "Enable In Animation", 1)
    slider("InDuration", "In", "Duration (s)", 0.55, 0.0, 4.0, min_allowed=0.0)
    slider("InDelay", "In", "Start Delay (s)", 0.0, 0.0, 4.0, min_allowed=0.0)

    section("InCurveSec", "In", "Curve & Easing", 3, 1)
    combo("InCurve", "In", "Easing Style", 3, EASING_CURVES)
    combo("InEaseDir", "In", "Ease Direction", 1, EASE_DIRS)
    slider("InCurveStrength", "In", "Curve Tension / Bounce", 1.0, 0.2, 3.0, min_allowed=0.2)

    section("InTransformSec", "In", "2D Position, Scale & Roll", 5, 1)
    slider("InPosX", "In", "Start Offset X", 0.0, -2.0, 2.0)
    slider("InPosY", "In", "Start Offset Y", -0.10, -2.0, 2.0)
    slider("InZoom", "In", "Start Zoom / Scale", 0.90, 0.0, 4.0, min_allowed=0.0)
    slider("InAspect", "In", "Start Aspect", 1.0, 0.2, 3.0, min_allowed=0.05)
    screw("InAngle", "In", "Start Angle (Roll)", 0.0, -720.0, 720.0)

    section("InVisualSec", "In", "Opacity & Blur", 2, 1)
    slider("InOpacity", "In", "Start Opacity", 1.0, 0.0, 1.0, min_allowed=0.0, max_allowed=1.0)
    slider("InBlur", "In", "Start Blur", 0.0, 0.0, 50.0, min_allowed=0.0)

    # ---- PAGE: Out ----
    checkbox("OutEnable", "Out", "Enable Out Animation", 1)
    checkbox("OutMirrorIn", "Out", "Mirror In Animation", 0)
    checkbox("OutMirrorInvert", "Out", "Invert Direction on Mirror", 1)
    slider("OutDuration", "Out", "Duration (s)", 0.50, 0.0, 4.0, min_allowed=0.0)
    slider("OutDelay", "Out", "End Padding (s)", 0.0, 0.0, 4.0, min_allowed=0.0)

    section("OutCurveSec", "Out", "Curve & Easing", 3, 1)
    combo("OutCurve", "Out", "Easing Style", 3, EASING_CURVES)
    combo("OutEaseDir", "Out", "Ease Direction", 0, EASE_DIRS)
    slider("OutCurveStrength", "Out", "Curve Tension / Bounce", 1.0, 0.2, 3.0, min_allowed=0.2)

    section("OutTransformSec", "Out", "2D Position, Scale & Roll", 5, 1)
    slider("OutPosX", "Out", "End Offset X", 0.0, -2.0, 2.0)
    slider("OutPosY", "Out", "End Offset Y", 0.10, -2.0, 2.0)
    slider("OutZoom", "Out", "End Zoom / Scale", 0.90, 0.0, 4.0, min_allowed=0.0)
    slider("OutAspect", "Out", "End Aspect", 1.0, 0.2, 3.0, min_allowed=0.05)
    screw("OutAngle", "Out", "End Angle (Roll)", 0.0, -720.0, 720.0)

    section("OutVisualSec", "Out", "Opacity & Blur", 2, 1)
    slider("OutOpacity", "Out", "End Opacity", 1.0, 0.0, 1.0, min_allowed=0.0, max_allowed=1.0)
    slider("OutBlur", "Out", "End Blur", 0.0, 0.0, 50.0, min_allowed=0.0)

    # ---- PAGE: Mid ----
    checkbox("MidEnable", "Mid", "Enable Mid Animation", 0)
    combo("MidWindowMode", "Mid", "Active Window", 0, ["Between In & Out", "Full Clip Duration"])
    slider("MidRamp", "Mid", "Fade Ramp (s)", 0.25, 0.0, 2.0, min_allowed=0.0)
    slider("MidSpeed", "Mid", "Master Speed (Hz)", 1.0, 0.05, 8.0, min_allowed=0.01)

    section("MidFloatSec", "Mid", "Float & Drift", 3, 1)
    combo("MidFloatStyle", "Mid", "Float Pattern", 0, ["Smooth Sine", "Figure-8", "Circular Orbit", "Organic Drift"])
    slider("MidFloatX", "Mid", "Float Amplitude X", 0.015, 0.0, 0.5, min_allowed=0.0)
    slider("MidFloatY", "Mid", "Float Amplitude Y", 0.02, 0.0, 0.5, min_allowed=0.0)

    section("MidPulseSec", "Mid", "Scale Pulse / Breath", 3, 1)
    slider("MidPulseAmount", "Mid", "Pulse Amount", 0.0, -0.5, 1.0)
    slider("MidPulseSpeed", "Mid", "Pulse Speed Multiplier", 1.0, 0.1, 8.0, min_allowed=0.05)
    checkbox("MidHeartbeat", "Mid", "Heartbeat Double-Pulse", 0)

    section("MidRotSec", "Mid", "Wobble & Spin", 2, 1)
    slider("MidWobbleAngle", "Mid", "2D Wobble Angle", 0.0, 0.0, 45.0, min_allowed=0.0)
    slider("MidSpinSpeed", "Mid", "Continuous Spin (deg/s)", 0.0, -360.0, 360.0)

    section("MidShakeSec", "Mid", "Handheld Camera Shake", 4, 0)
    slider("MidShakeAmp", "Mid", "Shake Position Amp", 0.0, 0.0, 0.2, min_allowed=0.0)
    slider("MidShakeRot", "Mid", "Shake Rotation Amp", 0.0, 0.0, 15.0, min_allowed=0.0)
    slider("MidShakeFreq", "Mid", "Shake Frequency (Hz)", 8.0, 1.0, 30.0, min_allowed=0.5)
    slider("MidShakeSeed", "Mid", "Shake Seed", 1.0, 0.0, 100.0)

    # ---- PAGE: Mask ----
    checkbox("MaskEnable", "Mask", "Enable Animated Mask", 0)
    combo("MaskShape", "Mask", "Mask Shape", 0, ["Rectangle", "Ellipse"])
    checkbox("MaskInvert", "Mask", "Invert Mask", 0)
    combo(
        "MaskAnimMode",
        "Mask",
        "Mask Animation",
        1,
        ["Static (No Mask Anim)", "Iris / Grow In & Out", "Horizontal Wipe In & Out", "Vertical Wipe In & Out", "Reveal on In Only"],
    )

    section("MaskGeomSec", "Mask", "Mask Geometry", 7, 1)
    slider("MaskCenterX", "Mask", "Center X", 0.5, -0.5, 1.5)
    slider("MaskCenterY", "Mask", "Center Y", 0.5, -0.5, 1.5)
    slider("MaskWidth", "Mask", "Width", 0.85, 0.0, 2.0, min_allowed=0.0)
    slider("MaskHeight", "Mask", "Height", 0.85, 0.0, 2.0, min_allowed=0.0)
    slider("MaskCornerRadius", "Mask", "Corner Radius", 0.08, 0.0, 1.0, min_allowed=0.0, max_allowed=1.0)
    screw("MaskAngle", "Mask", "Mask Rotation", 0.0, -180.0, 180.0)
    slider("MaskSoftEdge", "Mask", "Soft Edge", 0.005, 0.0, 0.25, min_allowed=0.0)

    section("MaskBorderSec", "Mask", "Border & Glow", 6, 1)
    checkbox("BorderEnable", "Mask", "Enable Border", 0)
    slider("BorderWidth", "Mask", "Border Width", 0.008, 0.001, 0.1, min_allowed=0.0005)
    slider("BorderSoftness", "Mask", "Border Softness", 0.002, 0.0, 0.05, min_allowed=0.0)
    checkbox("BorderGlowEnable", "Mask", "Enable Border Glow", 0)
    slider("BorderGlowGain", "Mask", "Glow Intensity", 2.0, 0.0, 10.0, min_allowed=0.0)
    slider("BorderGlowSize", "Mask", "Glow Radius", 15.0, 0.0, 100.0, min_allowed=0.0)

    color_rgba("Border", "Mask", "Border Color", 1, (1.0, 1.0, 1.0, 1.0))

    # ---- PAGE: Extras ----
    section("ExtrasMBSec", "Extras", "Motion Blur", 3, 1)
    checkbox("MBEnable", "Extras", "Enable Motion Blur", 0)
    slider("MBQuality", "Extras", "Motion Blur Quality", 4, 2, 10, integer=True, min_allowed=2, max_allowed=10)
    slider("MBShutter", "Extras", "Shutter Angle", 180.0, 0.0, 360.0, min_allowed=0.0, max_allowed=360.0)

    section("ExtrasEdgeSec", "Extras", "Edges & Base Transform", 7, 1)
    combo("EdgeMode", "Extras", "Edge Behavior", 0, ["Canvas (Transparent)", "Wrap (Tile)", "Duplicate (Clamp)", "Mirror (Reflect)"])
    slider("GlobalPosX", "Extras", "Resting Position X", 0.5, -1.0, 2.0)
    slider("GlobalPosY", "Extras", "Resting Position Y", 0.5, -1.0, 2.0)
    slider("GlobalSize", "Extras", "Resting Scale", 1.0, 0.0, 5.0, min_allowed=0.0)
    screw("GlobalAngle", "Extras", "Resting Angle", 0.0, -360.0, 360.0)
    slider("PivotX", "Extras", "Pivot X", 0.5, -1.0, 2.0)
    slider("PivotY", "Extras", "Pivot Y", 0.5, -1.0, 2.0)

    section("ExtrasShadowSec", "Extras", "Drop Shadow", 5, 1)
    checkbox("ShadowEnable", "Extras", "Enable Drop Shadow", 0)
    slider("ShadowDistance", "Extras", "Shadow Distance", 0.025, 0.0, 0.3, min_allowed=0.0)
    screw("ShadowAngle", "Extras", "Shadow Angle", -45.0, -180.0, 180.0)
    slider("ShadowSoftness", "Extras", "Shadow Softness", 0.015, 0.0, 0.2, min_allowed=0.0)
    slider("ShadowOpacity", "Extras", "Shadow Opacity", 0.65, 0.0, 1.0, min_allowed=0.0, max_allowed=1.0)

    color_rgba("Shadow", "Extras", "Shadow Color", 2, (0.0, 0.0, 0.0))

    # ---- PAGE: Info (Replaces duplicate Settings tab) ----
    add("InfoHeader", "Info", {
        "INPID_InputControl": "LabelControl",
        "LINKID_DataType": "Number",
        "INP_External": False,
        "INP_Passive": True,
        "LBLC_DropDownButton": False,
        "LINKS_Name": "Mr Win Animation v2.0 — 104 2D PNG Presets",
    })
    slider("MasterMix", "Info", "Global Animation Mix", 1.0, 0.0, 1.0, min_allowed=0.0, max_allowed=1.0)
    checkbox("AutoCompress", "Info", "Auto-Fit Timing on Short Clips", 1)
    checkbox("UseFrameRateOverride", "Info", "Override Timeline FPS", 0)
    slider("CustomFPS", "Info", "Custom FPS", 24.0, 1.0, 120.0, min_allowed=1.0)

    return controls


def render_user_controls(controls) -> str:
    lines = ["\t\t\t\t\tUserControls = ordered() {"]
    for cid, _page, spec, _inst in controls:
        lines.append(f"\t\t\t\t\t\t{cid} = {{")
        combo_items = spec.get("_combo_items")
        for k, v in spec.items():
            if k == "_combo_items":
                continue
            lines.append(f"\t\t\t\t\t\t\t{k} = {fmt_val(v)},")
        if combo_items:
            for item in combo_items:
                lines.append(f"\t\t\t\t\t\t\t{{ CCS_AddString = {lua_str(item)} }},")
        lines.append("\t\t\t\t\t\t},")
    lines.append("\t\t\t\t\t},")
    return "\n".join(lines)


def render_instance_inputs(controls) -> str:
    lines = [
        '\t\t\t\tMainInput1 = InstanceInput {',
        '\t\t\t\t\tSourceOp = "MM3_CtrlHub",',
        '\t\t\t\t\tSource = "Input",',
        '\t\t\t\t},',
    ]
    for cid, page, _spec, inst_extra in controls:
        lines.append(f"\t\t\t\t{cid} = InstanceInput {{")
        lines.append('\t\t\t\t\tSourceOp = "MM3_CtrlHub",')
        lines.append(f'\t\t\t\t\tSource = "{cid}",')
        lines.append(f'\t\t\t\t\tPage = {lua_str(page)},')
        for k, v in inst_extra.items():
            lines.append(f"\t\t\t\t\t{k} = {fmt_val(v)},")
        lines.append("\t\t\t\t},")
    return "\n".join(lines)


SPLINE_DEFS = []

PRESET_OUTPUT_SPECS = [
    ("EffPosX", 0.0, preset_sparse_expr("px", 0.0, "MM3_CtrlHub.InPosX", scale_by_intensity=True)),
    ("EffPosY", 0.0, preset_sparse_expr("py", 0.0, "MM3_CtrlHub.InPosY", scale_by_intensity=True)),
    ("EffZoom", 0.9, preset_zoom_expr("zoom", "MM3_CtrlHub.InZoom")),
    ("EffAspect", 1.0, preset_sparse_expr("aspect", 1.0, "MM3_CtrlHub.InAspect")),
    ("EffAngle", 0.0, preset_sparse_expr("angle", 0.0, "MM3_CtrlHub.InAngle", scale_by_intensity=True)),
    ("EffOpacity", 1.0, preset_sparse_expr("opacity", 0.0, "MM3_CtrlHub.InOpacity")),
    ("EffBlur", 0.0, preset_sparse_expr("blur", 0.0, "MM3_CtrlHub.InBlur", scale_by_intensity=True)),
    ("EffCurve", 3, preset_table_expr("curve", "MM3_CtrlHub.InCurve")),
    ("EffEaseDir", 1, "iif(MM3_CtrlHub.Preset > 0.5, 1, MM3_CtrlHub.InEaseDir)"),
    ("EffStrength", 1.0, preset_sparse_expr("strength", 1.0, "MM3_CtrlHub.InCurveStrength")),
    ("EffMidOn", 0, preset_sparse_expr("mid", 0, "MM3_CtrlHub.MidEnable")),
    ("EffMidStyle", 0, preset_sparse_expr("mstyle", 0, "MM3_CtrlHub.MidFloatStyle")),
    ("EffMidFX", 0.0, preset_sparse_expr("mfx", 0.0, "MM3_CtrlHub.MidFloatX", scale_by_intensity=True)),
    ("EffMidFY", 0.0, preset_sparse_expr("mfy", 0.0, "MM3_CtrlHub.MidFloatY", scale_by_intensity=True)),
    ("EffMidPulse", 0.0, preset_sparse_expr("mpulse", 0.0, "MM3_CtrlHub.MidPulseAmount", scale_by_intensity=True)),
    ("EffMidHB", 0, preset_sparse_expr("mhb", 0, "MM3_CtrlHub.MidHeartbeat")),
    ("EffMidWobble", 0.0, preset_sparse_expr("mwob", 0.0, "MM3_CtrlHub.MidWobbleAngle", scale_by_intensity=True)),
    ("EffMidSpin", 0.0, preset_sparse_expr("mspin", 0.0, "MM3_CtrlHub.MidSpinSpeed", scale_by_intensity=True)),
    ("EffMidShake", 0.0, preset_sparse_expr("mshake", 0.0, "MM3_CtrlHub.MidShakeAmp", scale_by_intensity=True)),
]


def render_ctrlhub_spline_inputs() -> str:
    lines = []
    for ctrl_id, spline_op, _val, _col in SPLINE_DEFS:
        lines.append(f"\t\t\t\t\t\t{ctrl_id} = Input {{")
        lines.append(f'\t\t\t\t\t\t\tSourceOp = "{spline_op}",')
        lines.append('\t\t\t\t\t\t\tSource = "Value",')
        lines.append("\t\t\t\t\t\t},")
    return "\n".join(lines)


def render_bezier_spline_nodes() -> str:
    lines = []
    for _ctrl_id, spline_op, val, (r, g, b) in SPLINE_DEFS:
        v = fmt_val(val)
        lines.append(f"\t\t\t\t{spline_op} = BezierSpline {{")
        lines.append(f"\t\t\t\t\tSplineColor = {{ Red = {r}, Green = {g}, Blue = {b} }},")
        lines.append("\t\t\t\t\tCtrlWZoom = false,")
        lines.append("\t\t\t\t\tNameSet = true,")
        lines.append("\t\t\t\t\tKeyFrames = {")
        lines.append(f"\t\t\t\t\t\t[0] = {{ {v}, RH = {{ 5, {v} }}, Flags = {{ Linear = true }} }},")
        lines.append(f"\t\t\t\t\t\t[15] = {{ {v}, LH = {{ 10, {v} }}, Flags = {{ Linear = true }} }},")
        lines.append("\t\t\t\t\t},")
        lines.append("\t\t\t\t},")
    return "\n".join(lines)


def render_preset_node() -> str:
    input_lines = [
        "\t\t\t\t\t\tBlend = Input { Value = 0, },",
        "\t\t\t\t\t\tInput = Input {",
        '\t\t\t\t\t\t\tSourceOp = "MM3_CtrlHub",',
        '\t\t\t\t\t\t\tSource = "Output",',
        "\t\t\t\t\t\t},",
    ]
    uc_lines = ["\t\t\t\t\tUserControls = ordered() {"]
    for name, default_val, expr in PRESET_OUTPUT_SPECS:
        input_lines.append(f"\t\t\t\t\t\t{name} = Input {{")
        input_lines.append(f"\t\t\t\t\t\t\tValue = {fmt_val(default_val)},")
        input_lines.append(f"\t\t\t\t\t\t\tExpression = {lua_str(expr)},")
        input_lines.append("\t\t\t\t\t\t},")
        uc_lines.append(f"\t\t\t\t\t\t{name} = {{")
        uc_lines.append('\t\t\t\t\t\t\tLINKID_DataType = "Number",')
        uc_lines.append('\t\t\t\t\t\t\tINPID_InputControl = "SliderControl",')
        uc_lines.append("\t\t\t\t\t\t\tINP_External = false,")
        uc_lines.append("\t\t\t\t\t\t\tINP_Passive = false,")
        uc_lines.append(f"\t\t\t\t\t\t\tINP_Default = {fmt_val(default_val)},")
        uc_lines.append(f'\t\t\t\t\t\t\tLINKS_Name = "{name}",')
        uc_lines.append("\t\t\t\t\t\t},")
    uc_lines.append("\t\t\t\t\t},")
    return "\n".join([
        "\t\t\t\tMM3_Preset = BrightnessContrast {",
        "\t\t\t\t\tCtrlWZoom = false,",
        "\t\t\t\t\tNameSet = true,",
        "\t\t\t\t\tInputs = {",
        *input_lines,
        "\t\t\t\t\t},",
        "\t\t\t\t\tViewInfo = OperatorInfo { Pos = { -520, 0 } },",
        *uc_lines,
        "\t\t\t\t},",
    ])


def generate_setting(controls) -> str:
    user_controls_block = render_user_controls(controls)
    instance_inputs_block = render_instance_inputs(controls)
    ctrlhub_spline_inputs = render_ctrlhub_spline_inputs()
    bezier_spline_nodes = render_bezier_spline_nodes()
    preset_node = render_preset_node()

    return f"""{{
\tTools = ordered() {{
\t\t{MACRO_ID} = MacroOperator {{
\t\t\tCtrlWZoom = false,
\t\t\tInputs = ordered() {{
{instance_inputs_block}
\t\t\t}},
\t\t\tOutputs = {{
\t\t\t\tMainOutput1 = InstanceOutput {{
\t\t\t\t\tSourceOp = "MM3_Shadow",
\t\t\t\t\tSource = "Output",
\t\t\t\t}},
\t\t\t}},
\t\t\tViewInfo = GroupInfo {{ Pos = {{ 0, 0 }} }},
\t\t\tTools = ordered() {{
\t\t\t\tMM3_CtrlHub = BrightnessContrast {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tBlend = Input {{ Value = 0, }},
{ctrlhub_spline_inputs}
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ -600, 0 }} }},
{user_controls_block}
\t\t\t\t}},
{preset_node}
\t\t\t\tMM3_Clock = BrightnessContrast {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tBlend = Input {{ Value = 0, }},
\t\t\t\t\t\tInput = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_Preset",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t\tFPS = Input {{
\t\t\t\t\t\t\tValue = 24,
\t\t\t\t\t\t\tExpression = {lua_str(EXPR_CLOCK_FPS)},
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ -470, 0 }} }},
\t\t\t\t\tUserControls = ordered() {{
\t\t\t\t\t\tFPS = {{
\t\t\t\t\t\t\tLINKID_DataType = "Number",
\t\t\t\t\t\t\tINPID_InputControl = "SliderControl",
\t\t\t\t\t\t\tINP_External = false,
\t\t\t\t\t\t\tINP_Passive = false,
\t\t\t\t\t\t\tINP_Default = 24,
\t\t\t\t\t\t\tLINKS_Name = "FPS",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t}},
\t\t\t\tMM3_Engine = BrightnessContrast {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tBlend = Input {{ Value = 0, }},
\t\t\t\t\t\tInput = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_Clock",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t\tInFactor = Input {{
\t\t\t\t\t\t\tValue = 0,
\t\t\t\t\t\t\tExpression = {lua_str(EXPR_IN_FACTOR)},
\t\t\t\t\t\t}},
\t\t\t\t\t\tOutFactor = Input {{
\t\t\t\t\t\t\tValue = 0,
\t\t\t\t\t\t\tExpression = {lua_str(EXPR_OUT_FACTOR)},
\t\t\t\t\t\t}},
\t\t\t\t\t\tMidWeight = Input {{
\t\t\t\t\t\t\tValue = 0,
\t\t\t\t\t\t\tExpression = {lua_str(EXPR_MID_WEIGHT)},
\t\t\t\t\t\t}},
\t\t\t\t\t\tTimeSec = Input {{
\t\t\t\t\t\t\tValue = 0,
\t\t\t\t\t\t\tExpression = {lua_str(EXPR_TIME_SEC)},
\t\t\t\t\t\t}},
\t\t\t\t\t\tMaskProgress = Input {{
\t\t\t\t\t\t\tValue = 1,
\t\t\t\t\t\t\tExpression = {lua_str(EXPR_MASK_PROGRESS)},
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ -410, 0 }} }},
\t\t\t\t\tUserControls = ordered() {{
\t\t\t\t\t\tInFactor = {{
\t\t\t\t\t\t\tLINKID_DataType = "Number",
\t\t\t\t\t\t\tINPID_InputControl = "SliderControl",
\t\t\t\t\t\t\tINP_External = false,
\t\t\t\t\t\t\tINP_Passive = false,
\t\t\t\t\t\t\tINP_Default = 0,
\t\t\t\t\t\t\tLINKS_Name = "InFactor",
\t\t\t\t\t\t}},
\t\t\t\t\t\tOutFactor = {{
\t\t\t\t\t\t\tLINKID_DataType = "Number",
\t\t\t\t\t\t\tINPID_InputControl = "SliderControl",
\t\t\t\t\t\t\tINP_External = false,
\t\t\t\t\t\t\tINP_Passive = false,
\t\t\t\t\t\t\tINP_Default = 0,
\t\t\t\t\t\t\tLINKS_Name = "OutFactor",
\t\t\t\t\t\t}},
\t\t\t\t\t\tMidWeight = {{
\t\t\t\t\t\t\tLINKID_DataType = "Number",
\t\t\t\t\t\t\tINPID_InputControl = "SliderControl",
\t\t\t\t\t\t\tINP_External = false,
\t\t\t\t\t\t\tINP_Passive = false,
\t\t\t\t\t\t\tINP_Default = 0,
\t\t\t\t\t\t\tLINKS_Name = "MidWeight",
\t\t\t\t\t\t}},
\t\t\t\t\t\tTimeSec = {{
\t\t\t\t\t\t\tLINKID_DataType = "Number",
\t\t\t\t\t\t\tINPID_InputControl = "SliderControl",
\t\t\t\t\t\t\tINP_External = false,
\t\t\t\t\t\t\tINP_Passive = false,
\t\t\t\t\t\t\tINP_Default = 0,
\t\t\t\t\t\t\tLINKS_Name = "TimeSec",
\t\t\t\t\t\t}},
\t\t\t\t\t\tMaskProgress = {{
\t\t\t\t\t\t\tLINKID_DataType = "Number",
\t\t\t\t\t\t\tINPID_InputControl = "SliderControl",
\t\t\t\t\t\t\tINP_External = false,
\t\t\t\t\t\t\tINP_Passive = false,
\t\t\t\t\t\t\tINP_Default = 1,
\t\t\t\t\t\t\tLINKS_Name = "MaskProgress",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t}},
\t\t\t\tMM3_Transparent = BrightnessContrast {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tAlpha = Input {{ Value = 1, }},
\t\t\t\t\t\tGain = Input {{ Value = 0, }},
\t\t\t\t\t\tInput = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_Engine",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ -330, 120 }} }},
\t\t\t\t}},
\t\t\t\tMM3_SolidWhite = BrightnessContrast {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tAlpha = Input {{ Value = 1, }},
\t\t\t\t\t\tGain = Input {{ Value = 0, }},
\t\t\t\t\t\tBrightness = Input {{ Value = 1, }},
\t\t\t\t\t\tInput = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_Transparent",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ -220, 210 }} }},
\t\t\t\t}},
\t\t\t\tMM3_MaskRect = RectangleMask {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tSolid = Input {{ Value = 1, }},
\t\t\t\t\t\tLevel = Input {{ Value = 1, Expression = "iif(MM3_CtrlHub.MaskShape < 0.5, 1, 0)", }},
\t\t\t\t\t\tInvert = Input {{ Value = 0, Expression = "iif(MM3_CtrlHub.MaskShape < 0.5, MM3_CtrlHub.MaskInvert, 0)", }},
\t\t\t\t\t\tCenter = Input {{ Value = {{ 0.5, 0.5 }}, Expression = "Point(MM3_CtrlHub.MaskCenterX, MM3_CtrlHub.MaskCenterY)", }},
\t\t\t\t\t\tWidth = Input {{ Value = 0.85, Expression = {lua_str(EXPR_MASK_WIDTH)}, }},
\t\t\t\t\t\tHeight = Input {{ Value = 0.85, Expression = {lua_str(EXPR_MASK_HEIGHT)}, }},
\t\t\t\t\t\tCornerRadius = Input {{ Value = 0.08, Expression = "MM3_CtrlHub.MaskCornerRadius", }},
\t\t\t\t\t\tAngle = Input {{ Value = 0, Expression = "MM3_CtrlHub.MaskAngle", }},
\t\t\t\t\t\tSoftEdge = Input {{ Value = 0.005, Expression = "MM3_CtrlHub.MaskSoftEdge", }},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ -330, -140 }} }},
\t\t\t\t}},
\t\t\t\tMM3_MaskEllipse = EllipseMask {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tPaintMode = Input {{ Value = FuID {{ "Add" }}, }},
\t\t\t\t\t\tSolid = Input {{ Value = 1, }},
\t\t\t\t\t\tLevel = Input {{ Value = 0, Expression = "iif(MM3_CtrlHub.MaskShape >= 0.5, 1, 0)", }},
\t\t\t\t\t\tInvert = Input {{ Value = 0, Expression = "iif(MM3_CtrlHub.MaskShape >= 0.5, MM3_CtrlHub.MaskInvert, 0)", }},
\t\t\t\t\t\tCenter = Input {{ Value = {{ 0.5, 0.5 }}, Expression = "Point(MM3_CtrlHub.MaskCenterX, MM3_CtrlHub.MaskCenterY)", }},
\t\t\t\t\t\tWidth = Input {{ Value = 0.85, Expression = {lua_str(EXPR_MASK_WIDTH)}, }},
\t\t\t\t\t\tHeight = Input {{ Value = 0.85, Expression = {lua_str(EXPR_MASK_HEIGHT)}, }},
\t\t\t\t\t\tAngle = Input {{ Value = 0, Expression = "MM3_CtrlHub.MaskAngle", }},
\t\t\t\t\t\tSoftEdge = Input {{ Value = 0.005, Expression = "MM3_CtrlHub.MaskSoftEdge", }},
\t\t\t\t\t\tEffectMask = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_MaskRect",
\t\t\t\t\t\t\tSource = "Mask",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ -220, -140 }} }},
\t\t\t\t}},
\t\t\t\tMM3_MaskedClip = Merge {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tBackground = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_Transparent",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t\tForeground = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_Engine",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t\tEffectMask = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_MaskEllipse",
\t\t\t\t\t\t\tSource = "Mask",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ -220, 60 }} }},
\t\t\t\t}},
\t\t\t\tMM3_MaskSwitch = Dissolve {{
\t\t\t\t\tTransitions = {{
\t\t\t\t\t\t[0] = "DFTDissolve",
\t\t\t\t\t}},
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tMix = Input {{ Value = 0, Expression = "MM3_CtrlHub.MaskEnable", }},
\t\t\t\t\t\tBackground = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_Engine",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t\tForeground = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_MaskedClip",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ -110, 0 }} }},
\t\t\t\t}},
\t\t\t\tMM3_BorderRect = RectangleMask {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tSolid = Input {{ Value = 0, }},
\t\t\t\t\t\tLevel = Input {{ Value = 1, Expression = "iif(MM3_CtrlHub.MaskShape < 0.5, 1, 0)", }},
\t\t\t\t\t\tBorderWidth = Input {{ Value = 0.008, Expression = "MM3_CtrlHub.BorderWidth", }},
\t\t\t\t\t\tCenter = Input {{ Value = {{ 0.5, 0.5 }}, Expression = "Point(MM3_CtrlHub.MaskCenterX, MM3_CtrlHub.MaskCenterY)", }},
\t\t\t\t\t\tWidth = Input {{ Value = 0.85, Expression = {lua_str(EXPR_MASK_WIDTH)}, }},
\t\t\t\t\t\tHeight = Input {{ Value = 0.85, Expression = {lua_str(EXPR_MASK_HEIGHT)}, }},
\t\t\t\t\t\tCornerRadius = Input {{ Value = 0.08, Expression = "MM3_CtrlHub.MaskCornerRadius", }},
\t\t\t\t\t\tAngle = Input {{ Value = 0, Expression = "MM3_CtrlHub.MaskAngle", }},
\t\t\t\t\t\tSoftEdge = Input {{ Value = 0.002, Expression = "MM3_CtrlHub.BorderSoftness", }},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ -110, 300 }} }},
\t\t\t\t}},
\t\t\t\tMM3_BorderEllipse = EllipseMask {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tPaintMode = Input {{ Value = FuID {{ "Add" }}, }},
\t\t\t\t\t\tSolid = Input {{ Value = 0, }},
\t\t\t\t\t\tLevel = Input {{ Value = 0, Expression = "iif(MM3_CtrlHub.MaskShape >= 0.5, 1, 0)", }},
\t\t\t\t\t\tBorderWidth = Input {{ Value = 0.008, Expression = "MM3_CtrlHub.BorderWidth", }},
\t\t\t\t\t\tCenter = Input {{ Value = {{ 0.5, 0.5 }}, Expression = "Point(MM3_CtrlHub.MaskCenterX, MM3_CtrlHub.MaskCenterY)", }},
\t\t\t\t\t\tWidth = Input {{ Value = 0.85, Expression = {lua_str(EXPR_MASK_WIDTH)}, }},
\t\t\t\t\t\tHeight = Input {{ Value = 0.85, Expression = {lua_str(EXPR_MASK_HEIGHT)}, }},
\t\t\t\t\t\tAngle = Input {{ Value = 0, Expression = "MM3_CtrlHub.MaskAngle", }},
\t\t\t\t\t\tSoftEdge = Input {{ Value = 0.002, Expression = "MM3_CtrlHub.BorderSoftness", }},
\t\t\t\t\t\tEffectMask = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_BorderRect",
\t\t\t\t\t\t\tSource = "Mask",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ 0, 300 }} }},
\t\t\t\t}},
\t\t\t\tMM3_BorderTint = ColorGain {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tGainRed = Input {{ Value = 1, Expression = "MM3_CtrlHub.BorderRed * MM3_CtrlHub.BorderAlpha", }},
\t\t\t\t\t\tGainGreen = Input {{ Value = 1, Expression = "MM3_CtrlHub.BorderGreen * MM3_CtrlHub.BorderAlpha", }},
\t\t\t\t\t\tGainBlue = Input {{ Value = 1, Expression = "MM3_CtrlHub.BorderBlue * MM3_CtrlHub.BorderAlpha", }},
\t\t\t\t\t\tGainAlpha = Input {{ Value = 1, Expression = "MM3_CtrlHub.BorderAlpha", }},
\t\t\t\t\t\tInput = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_SolidWhite",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ -110, 210 }} }},
\t\t\t\t}},
\t\t\t\tMM3_BorderLayer = Merge {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tBackground = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_Transparent",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t\tForeground = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_BorderTint",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t\tEffectMask = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_BorderEllipse",
\t\t\t\t\t\t\tSource = "Mask",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ 0, 210 }} }},
\t\t\t\t}},
\t\t\t\tMM3_BorderGlow = SoftGlow {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tFilter = Input {{ Value = FuID {{ "Fast Gaussian" }}, }},
\t\t\t\t\t\tThreshold = Input {{ Value = 0, }},
\t\t\t\t\t\tGain = Input {{ Value = 2, Expression = "MM3_CtrlHub.BorderGlowGain", }},
\t\t\t\t\t\tXGlowSize = Input {{ Value = 15, Expression = "MM3_CtrlHub.BorderGlowSize", }},
\t\t\t\t\t\tYGlowSize = Input {{ Value = 15, Expression = "MM3_CtrlHub.BorderGlowSize", }},
\t\t\t\t\t\tBlend = Input {{ Value = 0, Expression = "MM3_CtrlHub.BorderGlowEnable", }},
\t\t\t\t\t\tInput = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_BorderLayer",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ 0, 120 }} }},
\t\t\t\t}},
\t\t\t\tMM3_BorderComp = Merge {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tBlend = Input {{ Value = 0, Expression = {lua_str(EXPR_BORDER_BLEND)}, }},
\t\t\t\t\t\tBackground = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_MaskSwitch",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t\tForeground = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_BorderGlow",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ 0, 0 }} }},
\t\t\t\t}},
\t\t\t\tMM3_AnimBlur = Blur {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tFilter = Input {{ Value = FuID {{ "Fast Gaussian" }}, }},
\t\t\t\t\t\tLockXY = Input {{ Value = 1, }},
\t\t\t\t\t\tXBlurSize = Input {{ Value = 0, Expression = {lua_str(EXPR_ANIM_BLUR)}, }},
\t\t\t\t\t\tBlend = Input {{ Value = 0, Expression = {lua_str(EXPR_ANIM_BLUR_BLEND)}, }},
\t\t\t\t\t\tInput = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_BorderComp",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ 110, 0 }} }},
\t\t\t\t}},
\t\t\t\tMM3_AnimOpacity = BrightnessContrast {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tAlpha = Input {{ Value = 1, }},
\t\t\t\t\t\tGain = Input {{ Value = 1, Expression = {lua_str(EXPR_ANIM_OPACITY)}, }},
\t\t\t\t\t\tInput = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_AnimBlur",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ 220, 0 }} }},
\t\t\t\t}},
\t\t\t\tMM3_XF = Transform {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tCenter = Input {{ Value = {{ 0.5, 0.5 }}, Expression = {lua_str(EXPR_XF_CENTER)}, }},
\t\t\t\t\t\tPivot = Input {{ Value = {{ 0.5, 0.5 }}, Expression = {lua_str(EXPR_XF_PIVOT)}, }},
\t\t\t\t\t\tUseSizeAndAspect = Input {{ Value = 1, }},
\t\t\t\t\t\tSize = Input {{ Value = 1, Expression = {lua_str(EXPR_XF_SIZE)}, }},
\t\t\t\t\t\tAspect = Input {{ Value = 1, Expression = {lua_str(EXPR_XF_ASPECT)}, }},
\t\t\t\t\t\tAngle = Input {{ Value = 0, Expression = {lua_str(EXPR_XF_ANGLE)}, }},
\t\t\t\t\t\tEdges = Input {{ Value = 0, Expression = "MM3_CtrlHub.EdgeMode", }},
\t\t\t\t\t\tMotionBlur = Input {{ Value = 0, Expression = "MM3_CtrlHub.MBEnable", }},
\t\t\t\t\t\tQuality = Input {{ Value = 4, Expression = "MM3_CtrlHub.MBQuality", }},
\t\t\t\t\t\tShutterAngle = Input {{ Value = 180, Expression = "MM3_CtrlHub.MBShutter", }},
\t\t\t\t\t\tInput = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_AnimOpacity",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ 330, 0 }} }},
\t\t\t\t}},
\t\t\t\tMM3_Shadow = Shadow {{
\t\t\t\t\tCtrlWZoom = false,
\t\t\t\t\tNameSet = true,
\t\t\t\t\tInputs = {{
\t\t\t\t\t\tShadowOffset = Input {{ Value = {{ 0.517678, 0.482322 }}, Expression = {lua_str(EXPR_SHADOW_OFFSET)}, }},
\t\t\t\t\t\tSoftness = Input {{ Value = 0.015, Expression = "MM3_CtrlHub.ShadowSoftness", }},
\t\t\t\t\t\tRed = Input {{ Value = 0, Expression = "MM3_CtrlHub.ShadowRed", }},
\t\t\t\t\t\tGreen = Input {{ Value = 0, Expression = "MM3_CtrlHub.ShadowGreen", }},
\t\t\t\t\t\tBlue = Input {{ Value = 0, Expression = "MM3_CtrlHub.ShadowBlue", }},
\t\t\t\t\t\tAlpha = Input {{ Value = 0.65, Expression = "MM3_CtrlHub.ShadowOpacity", }},
\t\t\t\t\t\tBlend = Input {{ Value = 0, Expression = "MM3_CtrlHub.ShadowEnable", }},
\t\t\t\t\t\tInput = Input {{
\t\t\t\t\t\t\tSourceOp = "MM3_XF",
\t\t\t\t\t\t\tSource = "Output",
\t\t\t\t\t\t}},
\t\t\t\t\t}},
\t\t\t\t\tViewInfo = OperatorInfo {{ Pos = {{ 550, 0 }} }},
\t\t\t\t}},
{bezier_spline_nodes}
\t\t\t}},
\t\t}},
\t}},
\tActiveTool = "{MACRO_ID}",
}}
"""


def make_thumbnail_png(path: Path, width: int = 426, height: int = 240):
    rows = []
    cx, cy = width * 0.5, height * 0.5
    for y in range(height):
        row = bytearray([0])
        ny = y / height
        for x in range(width):
            nx = x / width
            r = int(14 + 18 * nx + 10 * (1 - ny))
            g = int(18 + 16 * nx + 14 * ny)
            b = int(34 + 36 * nx + 24 * (1 - ny))
            dx = (x - cx) / (width * 0.5)
            dy = (y - cy) / (height * 0.5)
            for ox, oy, alpha, col in [
                (-0.22, 0.05, 0.16, (56, 189, 248)),
                (-0.11, 0.025, 0.30, (99, 102, 241)),
            ]:
                ax, ay = abs(dx - ox), abs(dy - oy)
                if ax < 0.34 and ay < 0.44:
                    ex = max(0.0, ax - 0.27)
                    ey = max(0.0, ay - 0.37)
                    if ex * ex + ey * ey <= 0.07 * 0.07:
                        r = int(r * (1 - alpha) + col[0] * alpha)
                        g = int(g * (1 - alpha) + col[1] * alpha)
                        b = int(b * (1 - alpha) + col[2] * alpha)
            ax, ay = abs(dx), abs(dy)
            ex = max(0.0, ax - 0.27)
            ey = max(0.0, ay - 0.37)
            dist = (ex * ex + ey * ey) ** 0.5
            if ax < 0.34 and ay < 0.44 and dist <= 0.07:
                cr = int(36 + 50 * (dx + 0.35))
                cg = int(48 + 75 * (0.45 - dy))
                cb = int(110 + 95 * (dx + 0.35))
                if dist > 0.048 or (ax > 0.318 and ex == 0) or (ay > 0.418 and ey == 0):
                    t = max(0.0, min(1.0, (dx + 0.34) / 0.68))
                    r = int(56 * (1 - t) + 192 * t)
                    g = int(210 * (1 - t) + 132 * t)
                    b = int(255 * (1 - t) + 252 * t)
                else:
                    r, g, b = cr, cg, cb
                    px, py = dx * 1.1, dy
                    if -0.09 <= px <= 0.11 and abs(py) <= (0.11 - px) * 0.72:
                        r, g, b = 240, 248, 255
            row.extend((max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), 255))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    path.write_bytes(png)


def validate_setting(setting_text: str, controls) -> list[str]:
    errors = []
    brace_depth = 0
    i = 0
    n = len(setting_text)
    in_str = False
    while i < n:
        ch = setting_text[i]
        if in_str:
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "{":
                brace_depth += 1
            elif ch == "}":
                brace_depth -= 1
                if brace_depth < 0:
                    errors.append(f"Negative brace depth at char {i}")
                    break
        i += 1
    if in_str:
        errors.append("Unterminated string literal")
    if brace_depth != 0:
        errors.append(f"Unbalanced braces: depth={brace_depth}")
    if "math." in setting_text:
        errors.append("Found 'math.' inside .setting")

    tool_names = set(re.findall(r"\b(MM3_\w+)\s*=\s*(?:BrightnessContrast|RectangleMask|EllipseMask|Merge|Dissolve|ColorGain|SoftGlow|Blur|Transform|Shadow)\s*\{", setting_text))
    expected_tools = {
        "MM3_CtrlHub", "MM3_Preset", "MM3_Clock", "MM3_Engine", "MM3_Transparent",
        "MM3_SolidWhite", "MM3_MaskRect", "MM3_MaskEllipse", "MM3_MaskedClip", "MM3_MaskSwitch",
        "MM3_BorderRect", "MM3_BorderEllipse", "MM3_BorderTint", "MM3_BorderLayer",
        "MM3_BorderGlow", "MM3_BorderComp", "MM3_AnimBlur", "MM3_AnimOpacity",
        "MM3_XF", "MM3_Shadow",
    }
    if tool_names != expected_tools:
        errors.append(f"Tool mismatch: missing={expected_tools - tool_names}, extra={tool_names - expected_tools}")

    for ref in re.findall(r'SourceOp\s*=\s*"([^"]+)"', setting_text):
        if ref not in expected_tools:
            errors.append(f"Invalid SourceOp reference: {ref}")

    ctrl_ids = {cid for cid, _, _, _ in controls}
    for fld in re.findall(r"MM3_CtrlHub\.([A-Za-z0-9_]+)", setting_text):
        if fld not in ctrl_ids:
            errors.append(f"Missing UserControl on MM3_CtrlHub: {fld}")

    preset_ids = {name for name, _, _ in PRESET_OUTPUT_SPECS}
    for fld in re.findall(r"MM3_Preset\.([A-Za-z0-9_]+)", setting_text):
        if fld not in preset_ids:
            errors.append(f"Missing UserControl on MM3_Preset: {fld}")

    engine_ids = {"InFactor", "OutFactor", "MidWeight", "TimeSec", "MaskProgress"}
    for fld in re.findall(r"MM3_Engine\.([A-Za-z0-9_]+)", setting_text):
        if fld not in engine_ids:
            errors.append(f"Missing UserControl on MM3_Engine: {fld}")

    clock_ids = {"FPS"}
    for fld in re.findall(r"MM3_Clock\.([A-Za-z0-9_]+)", setting_text):
        if fld not in clock_ids:
            errors.append(f"Missing UserControl on MM3_Clock: {fld}")

    by_page = {}
    for cid, page, spec, _ in controls:
        by_page.setdefault(page, []).append((cid, spec))
    for page, items in by_page.items():
        idx = 0
        while idx < len(items):
            cid, spec = items[idx]
            if spec.get("LBLC_DropDownButton"):
                count = spec.get("LBLC_NumInputs", 0)
                if idx + count > len(items) - 1:
                    errors.append(f"Section {cid} on page {page} overflows")
                for offset in range(1, min(count + 1, len(items) - idx)):
                    sub_cid, sub_spec = items[idx + offset]
                    if sub_spec.get("INPID_InputControl") in ("LabelControl", "ColorControl"):
                        errors.append(f"Section {cid} swallows {sub_cid}")
            idx += 1

    return errors


def generate_preset_gallery_html(path: Path):
    """Generate a self-contained visual preset gallery with 104 animated preview boxes."""
    preset_json = json.dumps(
        [{"id": i, **p} for i, p in enumerate(PRESETS, 1)],
        separators=(",", ":"),
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Mr Win Animation — 104 Visual Animation Presets</title>
<style>
  :root {{
    --bg: #0f1117;
    --panel: #171a23;
    --card: #1d2230;
    --border: #2b3245;
    --text: #f3f4f6;
    --muted: #9ca3af;
    --accent: #38bdf8;
    --accent2: #a855f7;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", sans-serif;
    background: var(--bg); color: var(--text); padding: 24px;
  }}
  .header {{
    max-width: 1320px; margin: 0 auto 20px; display: flex; flex-wrap: wrap;
    align-items: center; justify-content: space-between; gap: 16px;
    background: var(--panel); border: 1px solid var(--border); border-radius: 14px; padding: 18px 22px;
  }}
  h1 {{ margin: 0; font-size: 20px; font-weight: 700; letter-spacing: -0.02em; }}
  .sub {{ color: var(--muted); font-size: 13px; margin-top: 4px; }}
  .controls {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
  input[type="search"] {{
    background: var(--bg); color: var(--text); border: 1px solid var(--border);
    border-radius: 8px; padding: 8px 12px; font-size: 13px; width: 220px; outline: none;
  }}
  input[type="search"]:focus {{ border-color: var(--accent); }}
  .pill {{
    background: var(--card); color: var(--muted); border: 1px solid var(--border);
    border-radius: 999px; padding: 6px 12px; font-size: 12px; font-weight: 600; cursor: pointer;
  }}
  .pill.active {{
    background: linear-gradient(135deg, var(--accent), var(--accent2));
    color: #090b10; border-color: transparent;
  }}
  .grid {{
    max-width: 1320px; margin: 0 auto;
    display: grid; grid-template-columns: repeat(auto-fill, minmax(185px, 1fr)); gap: 14px;
  }}
  .card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 10px; cursor: pointer; transition: border-color .15s, transform .15s;
  }}
  .card:hover {{ border-color: var(--accent); transform: translateY(-2px); }}
  .stage {{
    height: 108px; background: radial-gradient(circle at 50% 45%, #232a3d 0%, #11141d 100%);
    border-radius: 8px; overflow: hidden; display: flex; align-items: center; justify-content: center;
    perspective: 420px; position: relative;
  }}
  .png-box {{
    width: 48px; height: 48px; border-radius: 12px;
    background: linear-gradient(135deg, #38bdf8, #818cf8 55%, #c084fc);
    box-shadow: 0 8px 20px rgba(56, 189, 248, 0.25);
    display: flex; align-items: center; justify-content: center;
    font-weight: 800; font-size: 12px; color: #090b10; letter-spacing: 0.04em;
    will-change: transform, opacity, filter;
  }}
  .meta {{ margin-top: 9px; display: flex; align-items: baseline; justify-content: space-between; gap: 6px; }}
  .num {{ font-size: 11px; font-weight: 700; color: var(--accent); font-variant-numeric: tabular-nums; }}
  .cat {{ font-size: 10px; color: var(--muted); text-transform: uppercase; }}
  .name {{ font-size: 12.5px; font-weight: 600; margin-top: 3px; line-height: 1.3; color: var(--text); }}
  .toast {{
    position: fixed; bottom: 20px; right: 20px; background: #10b981; color: #04130d;
    padding: 10px 16px; border-radius: 10px; font-size: 13px; font-weight: 700;
    opacity: 0; pointer-events: none; transition: opacity .2s;
  }}
  .toast.show {{ opacity: 1; }}
</style>
</head>
<body>
  <div class="header">
    <div>
      <h1>Mr Win Animation — Visual Preset Gallery</h1>
      <div class="sub">104 animated PNG presets · Click any box to copy its preset name for DaVinci Resolve</div>
    </div>
    <div class="controls">
      <input id="search" type="search" placeholder="Search presets (e.g. 3D, spin, left)..." />
      <button class="pill active" data-cat="All">All (104)</button>
      <button class="pill" data-cat="Slide">Slide (16)</button>
      <button class="pill" data-cat="Zoom">Zoom (14)</button>
      <button class="pill" data-cat="Spin+Zoom">Spin+Zoom (16)</button>
      <button class="pill" data-cat="Spin">Spin (14)</button>
      <button class="pill" data-cat="Kinetic">Kinetic (20)</button>
      <button class="pill" data-cat="Combo">Combo (24)</button>
    </div>
  </div>
  <div id="grid" class="grid"></div>
  <div id="toast" class="toast"></div>
<script>
const PRESETS = {preset_json};
const grid = document.getElementById("grid");
const searchEl = document.getElementById("search");
const toastEl = document.getElementById("toast");
let activeCat = "All";

function showToast(msg) {{
  toastEl.textContent = msg;
  toastEl.classList.add("show");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => toastEl.classList.remove("show"), 1600);
}}

function categoryOf(name) {{
  return name.split(":")[0];
}}

function easeOut(t, curve) {{
  if (curve === 8) {{ const c1 = 1.7; const c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); }}
  if (curve === 9) {{ return t === 0 ? 0 : t === 1 ? 1 : Math.pow(2, -10 * t) * Math.sin((t * 10 - 0.75) * (2 * Math.PI / 3)) + 1; }}
  if (curve === 10) {{
    const n1 = 7.5625, d1 = 2.75;
    if (t < 1 / d1) return n1 * t * t;
    if (t < 2 / d1) return n1 * (t -= 1.5 / d1) * t + 0.75;
    if (t < 2.5 / d1) return n1 * (t -= 2.25 / d1) * t + 0.9375;
    return n1 * (t -= 2.625 / d1) * t + 0.984375;
  }}
  return 1 - Math.pow(1 - t, 3);
}}

const boxes = [];
const visibleBoxes = new Set();
const io = new IntersectionObserver(entries => {{
  for (const e of entries) {{
    if (e.isIntersecting) visibleBoxes.add(e.target._boxItem);
    else visibleBoxes.delete(e.target._boxItem);
  }}
}}, {{ rootMargin: "120px" }});

function render() {{
  const q = searchEl.value.trim().toLowerCase();
  grid.innerHTML = "";
  boxes.length = 0;
  visibleBoxes.clear();
  for (const p of PRESETS) {{
    const cat = categoryOf(p.name);
    if (activeCat !== "All" && cat !== activeCat) continue;
    if (q && !p.name.toLowerCase().includes(q) && !String(p.id).includes(q)) continue;
    const card = document.createElement("div");
    card.className = "card";
    const code = String(p.id).padStart(3, "0") + ": " + p.name;
    card.innerHTML = `
      <div class="stage"><div class="png-box">PNG</div></div>
      <div class="meta"><span class="num">#${{String(p.id).padStart(3, "0")}}</span><span class="cat">${{cat}}</span></div>
      <div class="name">${{p.name.replace(cat + ": ", "")}}</div>
    `;
    card.onclick = () => {{
      navigator.clipboard?.writeText(code).catch(() => {{}});
      showToast("Copied: " + code);
    }};
    grid.appendChild(card);
    const item = {{ p, el: card.querySelector(".png-box") }};
    card._boxItem = item;
    boxes.push(item);
    io.observe(card);
  }}
}}

document.querySelectorAll(".pill").forEach(btn => {{
  btn.onclick = () => {{
    document.querySelectorAll(".pill").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    activeCat = btn.dataset.cat;
    render();
  }};
}});
searchEl.oninput = render;
render();

function tick(now) {{
  const cycle = (now % 2400) / 2400; // 2.4s loop: 0..0.42 in, 0.42..0.75 hold/mid, 0.75..1 out
  let outF = 0, midW = 0;
  if (cycle > 0.75) outF = Math.pow((cycle - 0.75) / 0.25, 2);
  else if (cycle >= 0.42) midW = 1;
  const tSec = now / 1000;
  for (const item of visibleBoxes) {{
    const p = item.p;
    const factor = cycle < 0.42 ? (1 - easeOut(cycle / 0.42, p.curve)) : outF;
    const sign = cycle > 0.75 ? -1 : 1;
    let dx = p.px * 44 * factor * sign;
    let dy = -p.py * 34 * factor * sign;
    let sc = 1 + (p.zoom - 1) * factor;
    let sx = sc * (1 + (p.aspect - 1) * factor * 0.4);
    let sy = sc / Math.max(0.4, (1 + (p.aspect - 1) * factor * 0.4));
    let ang = p.angle * factor * sign;
    let rx = p.pitch * factor * sign;
    let ry = p.yaw * factor * sign;
    let tz = p.zmove * 55 * factor;
    let op = 1 + (p.opacity - 1) * factor;
    let bl = p.blur * factor * 0.25;
    if (p.mid && midW > 0) {{
      dx += p.mfx * 160 * Math.sin(tSec * 4) + p.mshake * 140 * Math.sin(tSec * 28);
      dy += p.mfy * 160 * Math.cos(tSec * 4.5) + p.mshake * 140 * Math.cos(tSec * 31);
      const pulse = p.mpulse * 0.5 * (1 - Math.cos(tSec * 6));
      sx += pulse; sy += pulse;
      ang += p.mwob * Math.sin(tSec * 5) + p.mspin * (tSec % 10);
      rx += p.mps * Math.sin(tSec * 4);
      ry += p.mys * Math.cos(tSec * 3.5);
    }}
    item.el.style.transform = `translate3d(${{dx.toFixed(1)}}px, ${{dy.toFixed(1)}}px, ${{tz.toFixed(1)}}px) rotateX(${{rx.toFixed(1)}}deg) rotateY(${{ry.toFixed(1)}}deg) rotate(${{ang.toFixed(1)}}deg) scale(${{sx.toFixed(3)}}, ${{sy.toFixed(3)}})`;
    item.el.style.opacity = Math.max(0, Math.min(1, op)).toFixed(3);
    item.el.style.filter = bl > 0.2 ? `blur(${{bl.toFixed(1)}}px)` : "none";
  }}
  requestAnimationFrame(tick);
}}
requestAnimationFrame(tick);
</script>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def main():
    controls = build_controls()
    setting_text = generate_setting(controls)
    errors = validate_setting(setting_text, controls)
    if errors:
        raise SystemExit("Validation failed:\n" + "\n".join(errors))

    setting_path = WORKSPACE / f"{PLUGIN_NAME}.setting"
    png_path = WORKSPACE / f"{PLUGIN_NAME}.png"
    drfx_path = WORKSPACE / BUNDLE_FILE
    gallery_path = WORKSPACE / f"{PLUGIN_NAME} - Preset Gallery.html"

    setting_path.write_text(setting_text, encoding="utf-8")
    make_thumbnail_png(png_path)
    generate_preset_gallery_html(gallery_path)

    arc_dir = f"Edit/Effects/{PLUGIN_NAME}"
    with zipfile.ZipFile(drfx_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(setting_path, f"{arc_dir}/{PLUGIN_NAME}.setting")
        zf.write(png_path, f"{arc_dir}/{PLUGIN_NAME}.png")

    pages = len({p for _, p, _, _ in controls})
    print(f"OK: {len(controls)} user controls across {pages} pages, {len(PRESETS)} presets")
    print(f"Generated: {setting_path} ({setting_path.stat().st_size} bytes)")
    print(f"Generated: {png_path} ({png_path.stat().st_size} bytes)")
    print(f"Generated: {drfx_path} ({drfx_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
