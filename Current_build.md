# AEGIS Current Build

## Purpose

AEGIS is a Windows desktop system for observing selected GTA V HUD state and presenting brief tactical guidance in a transparent, click-through overlay. The current working pipeline captures the desktop, locates and crops the GTA V client window, extracts visible health-bar fill, armor-bar fill, and wanted-level star count, records per-frame measurements, runs a multi-signal deterministic tactical reasoning engine, and delivers contextual advisory cards to the overlay.

This is a computer-vision and rule-based reasoning pipeline. It does not read GTA V memory, connect to game internals, or use an external LLM in the current build.

## Current status

- Desktop capture, fusion/perception, and overlay run as separate processes.
- **Three HUD perception signals active:**
  - Health % extracted via green/red channel differential
  - Armor % extracted via blue channel differential
  - Wanted level (0–5 stars) detected via column-band color counting above the minimap
- Frames where the expected health and armor HUD colors are not visible are skipped via HUD visibility gating.
- Full perception state (health, armor, wanted, client size, advisory) is written to a timestamped JSONL session log.
- **Deterministic Tactical Reasoning Engine:** Combines health, armor, and wanted level across 9 priority-ordered rules to generate contextual advice cards (e.g. "Disengage immediately", "Take cover now", "Pursuit without protection", "Police alerted", "Heat cleared").
- The overlay supports three severity color themes: `critical` (red), `warning` (amber), and `info` (blue).
- In normal, stable gameplay the overlay is completely silent and does not duplicate native HUD gauges.
- 41 unit/integration tests pass (1 skipped live smoke test), zero `unittest.mock` in `src/`.
- Perception calibration note: Health reading accuracy is sensitive to in-game HUD safe-zone and scaling settings (open defect documented in `Handoff.md`).

## Runtime architecture

`run_aegis.py` starts three child processes and creates two named shared-memory buffers:

1. **Capture** (`src/capture/capture_process.py`): Uses `dxcam` with DXGI Desktop Duplication to capture BGRA frames. The configured target is 30 FPS and the current frame size is 1920×1080.
2. **Fusion and perception** (`src/fusion/fusion_process.py`): Reads captured frames, finds the GTA V window, crops its client area, checks whether the HUD appears visible, extracts health, armor, and wanted level, runs `generate_advisory()`, logs per-frame state, and publishes to the state ring.
3. **Overlay** (`src/overlay/overlay_process.py`): Uses GLFW, PyOpenGL, and PyImGui to display a transparent topmost window over the GTA V window. It follows the game window, is click-through (`MOUSE_PASSTHROUGH`), and renders temporary advisory cards when present.

The capture ring stores full image frames. A separate fixed-size shared-memory state ring (512-byte metadata) stores compact JSON messages. The state ring is latest-wins: the overlay selects the newest complete frame state instead of displaying a queue of stale messages.

The launcher checks child exit codes and shuts down the process group if a worker fails. Ctrl+C signals a clean shutdown. Windows Administrator elevation is required by the current DXGI capture setup.

## Perception signals

### 1. Health Bar (`src/perception/health_extractor.py`)
Vectorized BGR channel differential (`G - max(R, B) >= green_delta`; `R - max(G, B) >= red_delta` for critical flashing state). Column-density aggregation provides height-invariant fill fraction (0.0 to 1.0).

### 2. Armor Bar (`src/perception/armor_extractor.py`)
Vectorized BGR channel differential (`B - max(G, R) >= blue_delta`). Located adjacent to the health bar in GTA V's HUD. Column-density aggregation provides fill fraction (0.0 to 1.0).

### 3. Wanted Stars (`src/perception/wanted_extractor.py`)
Scans a horizontal strip above the minimap divided into 5 columns. Identifies active stars using yellow (`R >= 180, G >= 140, B <= 130`) and white flash (`R >= 200, G >= 200, B >= 200`) pixel density (>15% per column). Enforces left-to-right filling (first empty column stops evaluation), returning 0 to 5.

### Calibrated HUD ROIs (1080p Windowed Borderless)

| Region | Normalized bounds | Approximate pixel bounds at 1920×1080 |
|---|---|---|
| Health | x 0.016–0.086, y 0.968–0.980 | x 30–165, y 1045–1059 |
| Armor | x 0.086–0.122, y 0.968–0.980 | x 165–234, y 1045–1059 |
| Minimap | x 0.015–0.185, y 0.700–0.985 | x 29–355, y 756–1064 |
| Wanted Stars | x 0.095–0.185, y 0.645–0.665 | x 182–355, y 697–718 |

## Deterministic Tactical Reasoning (`src/reasoning/tactical_engine.py`)

A pure-function decision engine combining all three signals. Evaluates priority-ordered rules to return tactical cards or `None`:

1. `health <= 0.15 and wanted >= 3`: "Disengage immediately" (critical, 6s)
2. `health <= 0.30 and wanted >= 1`: "Take cover now" (critical, 5s)
3. `health <= 0.30 and wanted == 0`: "Find cover and heal" (warning, 5s)
4. `wanted >= 4`: "Extreme heat" (critical, 6s)
5. `wanted == 3 and armor <= 0.10`: "Pursuit without protection" (warning, 5s)
6. `health_drop >= 0.20 and wanted >= 2`: "Taking fire under pursuit" (warning, 4s)
7. `health_drop >= 0.12`: "Taking heavy damage" (warning, 4s)
8. `wanted_rose (0 -> 1+)`: "Police alerted" (info, 4s)
9. `wanted_dropped (N -> 0)`: "Heat cleared" (info, 3s)
10. Default: `None` (silence)

## Overlay behavior

The overlay leaves GTA V's native HUD visible. In ordinary play it displays nothing. When fusion publishes an advisory, the overlay renders a compact card with rounded corners and themed accent/background colors in the right-center region (`59% X, 38% Y`), expiring after its TTL.

Severities supported:
- **Critical** (accent: `0.84, 0.23, 0.12, 0.96`, bg: `0.16, 0.035, 0.02, 0.93`)
- **Warning** (accent: `0.82, 0.49, 0.06, 0.96`, bg: `0.14, 0.09, 0.015, 0.93`)
- **Info** (accent: `0.30, 0.65, 0.90, 0.96`, bg: `0.04, 0.08, 0.14, 0.93`)

## Perception session logs

`src/perception/session_logger.py` creates one file per fusion-process session under `logs/perception/`:

`perception-YYYYMMDD-HHMMSS.jsonl`

Each line contains:
- UTC wall-clock timestamp and Unix timestamp
- captured frame ID and capture timestamp
- `health_pct`, `armor_pct`, and `wanted_level`
- detected GTA V client width and height
- applied `health_roi`
- `advisory` object (when one was generated)

## Main source map

| File | Responsibility |
|---|---|
| `run_aegis.py` | Configuration, shared-memory setup, process lifecycle |
| `src/capture/capture_process.py` | DXGI desktop capture |
| `src/fusion/fusion_process.py` | Client crop, 3-signal extraction, reasoning invocation, state/log publication |
| `src/perception/health_extractor.py` | Health fill and HUD visibility detection |
| `src/perception/armor_extractor.py` | Armor bar fill extraction via blue differential |
| `src/perception/wanted_extractor.py` | Wanted level detection (0–5 stars) via column-band counting |
| `src/reasoning/tactical_engine.py` | Multi-signal deterministic tactical reasoning engine |
| `src/perception/session_logger.py` | JSONL per-frame session log |
| `src/ipc/ring_buffer.py` | Shared-memory frame and latest-state buffers |
| `src/overlay/overlay_process.py` | Transparent click-through advisory overlay (critical, warning, info) |
| `src/config.py` | YAML loading and validation |
| `configs/gta_v.yaml` | GTA V capture/perception calibration and ROIs |
| `configs/system.yaml` | System, overlay, IPC, and logging settings |
