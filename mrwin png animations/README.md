# Mr Win Animation

Open-source, keyframe-free **DaVinci Resolve** animation plugin built for PNGs, logos, titles, graphics, video clips, and Adjustment Clips. Works on both **DaVinci Resolve Free and Studio (18 / 19 / 20)** on macOS, Windows, and Linux.

---

## Features

- **104 Built-In PNG Animation Presets (`Presets` tab):**
  - **Slide (16):** Left, Right, Top, Bottom, 4 Diagonals, Whip Blur, Overshoot, Bounce Drop, Elastic Rise.
  - **Zoom (14):** Bounce Pop, Elastic Spring, Back Overshoot, Macro Punch, Squash & Stretch, Soft Focus Emerge.
  - **Spin + Zoom (16):** 360°/720° Vortex, Spirals, Quarter-Turn Snaps, Tilt-Whip, Pendulum Zoom.
  - **Spin (14):** 360°/720° Whips, Quarter Tilts, Windup Back 180°, Corner Hinge Drops, Roll-Ins.
  - **Kinetic (20):** Elastic Swings, Drop & Squash, Whip Zooms, Spiral Pull-Backs, Blur Drifts.
  - **Combo (24):** Hover Float, Figure-8 Drift, Circular Orbit, Heartbeat Pulse, Camera Shake, Slow Spin, Lower-Third Snap.
- **11 Easing Curves × 3 Directions:** `Linear`, `Sine`, `Quad`, `Cubic`, `Quart`, `Quint`, `Expo`, `Circ`, `Back`, `Elastic`, `Bounce` (`Ease In`, `Ease Out`, `Ease In-Out`) with adjustable **Curve Tension / Bounce**.
- **Independent In, Out & Mid Controls:** Includes **Mirror In Animation** (with direction inversion) and smoothstep **Fade Ramp** for ambient Mid motion.
- **Animated Mask, Border & Glow (`Mask` tab):** `Rectangle` (with Corner Radius) and `Ellipse` masks with `Iris`, `Horizontal Wipe`, `Vertical Wipe`, and `Reveal on In Only` modes, plus RGBA border and `SoftGlow` halo.
- **Extras (`Extras` tab):** Optional **Motion Blur** (off by default for fast playback), **Edge Behavior** (`Canvas`, `Wrap`, `Duplicate`, `Mirror`), Resting Transform & Pivot, and **Drop Shadow** (`Shadow Distance`, `Shadow Angle`, `Softness`, `Opacity`, `Color`).
- **Auto-Fit Timing (`Info` tab):** Automatically adapts to any timeline FPS (`23.976`, `24`, `30`, `60`, etc.) and compresses In/Out durations on short clips.

---

## Download & Install

### 1-Click Install (Recommended)
1. Download **`MrWinAnimation.drfx`** from this repository.
2. Open **DaVinci Resolve**.
3. Double-click **`MrWinAnimation.drfx`** (or drag and drop it onto Resolve's Effects panel / Fusion page) and click **Install**.
4. On the **Edit** page, go to **Effects > Toolbox > Effects > Mr Win Animation** and drag **Mr Win Animation** onto any PNG, graphic, or clip.

### Manual Install
Copy `Mr Win Animation.setting` and `Mr Win Animation.png` into your DaVinci Resolve Templates folder:
- **macOS:** `~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Templates/Edit/Effects/Mr Win Animation/`
- **Windows:** `%AppData%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Templates\Edit\Effects\Mr Win Animation\`
- **Linux:** `~/.local/share/DaVinciResolve/Fusion/Templates/Edit/Effects/Mr Win Animation/`

---

## Visual Preset Gallery

Open **`Mr Win Animation - Preset Gallery.html`** in any web browser to preview all **104 animations** with category filters, search, and 1-click copy for preset names.

---

## Build & Validate from Source

Requires Python 3.10+ (zero external dependencies):

```bash
python3 scripts/build.py
python3 scripts/validate.py
```

- `scripts/build.py` generates `Mr Win Animation.setting`, `Mr Win Animation.png`, `Mr Win Animation - Preset Gallery.html`, and packages `MrWinAnimation.drfx`.
- `scripts/validate.py` verifies Lua expression block syntax, all 11 easing curves, and clip timeline simulations.

---

## License

Released under the [MIT License](LICENSE).
