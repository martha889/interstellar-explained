"""Phase 08 — Inside the Tesseract: 4-D Hypercube Projection and ITU Morse Watch Signal.

After crossing Gargantua's outer event horizon and ejecting from Ranger 2, Cooper is caught
inside the tesseract—a three-dimensional spatial representation of a four-dimensional hypercube
constructed by the bulk beings, where time in Murph's bedroom appears as a physical dimension.

This module implements:
  1. The 4-D hypercube (tesseract) geometry: 16 vertices in {-1, +1}^4 and 32 edges connecting
     vertex pairs at Hamming distance 1 (`tesseract_edges()`).
  2. Rigid SO(4) rotations in the (x, w), (y, w), and (z, w) bulk planes that preserve all
     Euclidean lengths and angles (`rotate4()`).
  3. Two-stage perspective projection from 4-D (x, y, z, w) -> 3-D -> 2-D screen coordinates
     (`project_4d_to_2d()`).
  4. Standard ITU-R M.1677 Morse code encoding (`morse(text)`) and the gravitational-twitch
     schedule on Murph's wristwatch second hand (`watch_signal()`), with the worked example
     "STAY" pushed through the bedroom bookshelf.
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from common import PALETTE

HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"

# --- Default projection and Morse timing constants ---
DEFAULT_D4 = 3.2                  # 4-D camera distance along w axis (must exceed sqrt(4)=2) # approx
DEFAULT_D3 = 4.0                  # 3-D camera distance along z axis # approx
DEFAULT_MORSE_UNIT_S = 0.45       # Watch second-hand ITU dot duration (s) # approx

ITU_MORSE_TABLE: dict[str, str] = {
    "A": ".-",
    "B": "-...",
    "C": "-.-.",
    "D": "-..",
    "E": ".",
    "F": "..-.",
    "G": "--.",
    "H": "....",
    "I": "..",
    "J": ".---",
    "K": "-.-",
    "L": ".-..",
    "M": "--",
    "N": "-.",
    "O": "---",
    "P": ".--.",
    "Q": "--.-",
    "R": ".-.",
    "S": "...",
    "T": "-",
    "U": "..-",
    "V": "...-",
    "W": ".--",
    "X": "-..-",
    "Y": "-.--",
    "Z": "--..",
    "0": "-----",
    "1": ".----",
    "2": "..---",
    "3": "...--",
    "4": "....-",
    "5": ".....",
    "6": "-....",
    "7": "--...",
    "8": "---..",
    "9": "----.",
}


def _extract_points_4d(points) -> np.ndarray:
    """Accept either a (N, 4) array-like or a dict containing 'vertices'/'points'."""
    if isinstance(points, dict):
        arr = points.get("vertices", points.get("points"))
    else:
        arr = points
    pts = np.asarray(arr, dtype=float)
    if pts.ndim != 2 or pts.shape[1] != 4:
        raise ValueError(f"Expected (N, 4) array of 4-D points, got shape {pts.shape}")
    return pts


def tesseract_edges() -> dict:
    """Construct the 16 vertices in {-1, +1}^4 and 32 edges of the unit 4-D hypercube.

    Two vertices are joined by an edge iff they differ in exactly one coordinate
    (Euclidean edge length = 2.0, vertex norm = 2.0).
    """
    vertices = np.array(
        [[(1.0 if (idx >> b) & 1 else -1.0) for b in range(4)] for idx in range(16)],
        dtype=float,
    )
    edges: list[tuple[int, int]] = []
    for i in range(16):
        for b in range(4):
            j = i ^ (1 << b)
            if i < j:
                edges.append((i, j))

    return {
        "vertices": vertices,
        "points": vertices,
        "edges": edges,
        "n_vertices": int(vertices.shape[0]),
        "n_edges": len(edges),
    }


def rotate4(
    points,
    a_xw: float = 0.0,
    a_yw: float = 0.0,
    a_zw: float = 0.0,
) -> dict:
    """Rotate 4-D points by angles `a_xw`, `a_yw`, `a_zw` (radians) in the (x, w),
    (y, w), and (z, w) coordinate planes.

    Because the composite matrix R = R_zw @ R_yw @ R_xw belongs to SO(4), Euclidean
    norms and pairwise edge lengths are preserved to machine precision.
    """
    pts = _extract_points_4d(points)

    cx, sx = math.cos(float(a_xw)), math.sin(float(a_xw))
    cy, sy = math.cos(float(a_yw)), math.sin(float(a_yw))
    cz, sz = math.cos(float(a_zw)), math.sin(float(a_zw))

    r_xw = np.array([
        [cx, 0.0, 0.0, -sx],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [sx, 0.0, 0.0, cx],
    ], dtype=float)

    r_yw = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, cy, 0.0, -sy],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, sy, 0.0, cy],
    ], dtype=float)

    r_zw = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, cz, -sz],
        [0.0, 0.0, sz, cz],
    ], dtype=float)

    r_total = r_zw @ r_yw @ r_xw
    rotated = pts @ r_total.T

    return {
        "points": rotated,
        "vertices": rotated,
        "rotation_matrix": r_total,
        "norms": np.linalg.norm(rotated, axis=1),
        "a_xw": float(a_xw),
        "a_yw": float(a_yw),
        "a_zw": float(a_zw),
    }


def project_4d_to_2d(
    points,
    d4: float = DEFAULT_D4,
    d3: float = DEFAULT_D3,
) -> dict:
    """Two-stage perspective projection from 4-D (x, y, z, w) -> 3-D -> 2-D (x_2d, y_2d).

    Stage 1 projects from a 4-D viewpoint at w = d4 onto the 3-D hyperplane w = 0:
        (x3, y3, z3) = (x, y, z) * d4 / (d4 - w)
    Stage 2 applies a fixed viewing tilt in 3-D and projects from z = d3 onto z = 0:
        (x2, y2) = (x3_tilted, y3_tilted) * d3 / (d3 - z3_tilted)
    """
    pts = _extract_points_4d(points)
    d4_f = float(d4)
    d3_f = float(d3)

    scale_4d = d4_f / (d4_f - pts[:, 3])
    xyz_3d = pts[:, :3] * scale_4d[:, None]

    # Mild isometric-like viewing rotation in 3-D so inner and outer cubes separate cleanly
    pitch = 0.38
    yaw = 0.52
    cp, sp = math.cos(pitch), math.sin(pitch)
    cy, sy = math.cos(yaw), math.sin(yaw)

    x1 = cy * xyz_3d[:, 0] + sy * xyz_3d[:, 2]
    z1 = -sy * xyz_3d[:, 0] + cy * xyz_3d[:, 2]
    y2 = cp * xyz_3d[:, 1] - sp * z1
    z2 = sp * xyz_3d[:, 1] + cp * z1

    scale_3d = d3_f / (d3_f - z2)
    x_2d = x1 * scale_3d
    y_2d = y2 * scale_3d
    xy = np.column_stack([x_2d, y_2d])

    return {
        "xy": xy,
        "x": x_2d,
        "y": y_2d,
        "xyz_3d": xyz_3d,
        "scale_4d": scale_4d,
        "scale_3d": scale_3d,
        "d4": d4_f,
        "d3": d3_f,
    }


def morse(text: str = "STAY") -> list[tuple[bool, int]]:
    """Encode `text` into standard ITU-R M.1677 Morse timing intervals
    `[(on: bool, units: int), ...]`.

    Timing convention (SPEC.md):
      * dot ('.')       : (True, 1)
      * dash ('-')      : (True, 3)
      * intra-letter gap: (False, 1)
      * inter-letter gap: (False, 3)
      * inter-word gap  : (False, 7)
    """
    words = [w for w in text.upper().strip().split() if w]
    schedule: list[tuple[bool, int]] = []

    for w_idx, word in enumerate(words):
        if w_idx > 0:
            schedule.append((False, 7))
        valid_chars = [ch for ch in word if ch in ITU_MORSE_TABLE]
        for c_idx, ch in enumerate(valid_chars):
            if c_idx > 0:
                schedule.append((False, 3))
            pattern = ITU_MORSE_TABLE[ch]
            for s_idx, sym in enumerate(pattern):
                if s_idx > 0:
                    schedule.append((False, 1))
                schedule.append((True, 1 if sym == "." else 3))

    return schedule


def watch_signal(text: str = "STAY", unit_s: float = DEFAULT_MORSE_UNIT_S) -> dict:
    """Convert a Morse-encoded message into second-hand twitch timestamps for Murph's watch.

    Returns pulse start/end arrays, a step-function waveform `(t_s, signal)`, and total
    ITU units and duration in seconds.
    """
    sched = morse(text)
    unit = float(unit_s)

    pulse_start: list[float] = []
    pulse_end: list[float] = []
    pulse_dur: list[float] = []
    t_wave: list[float] = [0.0]
    y_wave: list[float] = [0.0]

    cursor_units = 0
    for on, units in sched:
        t0 = cursor_units * unit
        t1 = (cursor_units + units) * unit
        val = 1.0 if on else 0.0
        t_wave.extend([t0, t1])
        y_wave.extend([val, val])
        if on:
            pulse_start.append(t0)
            pulse_end.append(t1)
            pulse_dur.append(units * unit)
        cursor_units += units

    t_wave.append(cursor_units * unit)
    y_wave.append(0.0)

    return {
        "text": text.upper().strip(),
        "unit_s": unit,
        "morse": sched,
        "total_units": int(cursor_units),
        "total_duration_s": float(cursor_units * unit),
        "pulse_start_s": np.asarray(pulse_start, dtype=float),
        "pulse_end_s": np.asarray(pulse_end, dtype=float),
        "pulse_duration_s": np.asarray(pulse_dur, dtype=float),
        "twitch_times_s": np.asarray(pulse_start, dtype=float),
        "t_s": np.asarray(t_wave, dtype=float),
        "signal": np.asarray(y_wave, dtype=float),
    }


def _plot_tesseract_and_morse(tess: dict, stay_sig: dict, sos_sig: dict) -> Path:
    fig = plt.figure(figsize=(11.0, 7.6), facecolor=PALETTE["fig_bg"])
    gs = fig.add_gridspec(2, 2, height_ratios=[1.35, 1.0])

    # Top row: two 4-D rotation poses of the tesseract projected to 2-D
    poses = [
        (0.45, 0.25, 0.15, "Tesseract Pose A: (a_xw=0.45, a_yw=0.25, a_zw=0.15 rad)"),
        (1.05, 0.70, 0.40, "Tesseract Pose B: (a_xw=1.05, a_yw=0.70, a_zw=0.40 rad)"),
    ]
    for idx, (axw, ayw, azw, title) in enumerate(poses):
        ax = fig.add_subplot(gs[0, idx], facecolor=PALETTE["ax_bg"])
        rot = rotate4(tess["vertices"], axw, ayw, azw)
        proj = project_4d_to_2d(rot["points"])
        xy = proj["xy"]
        w_coord = rot["points"][:, 3]

        for i, j in tess["edges"]:
            w_mean = 0.5 * (w_coord[i] + w_coord[j])
            col = PALETTE["amber"] if w_mean >= 0.0 else PALETTE["ice"]
            alpha = 0.88 if w_mean >= 0.0 else 0.55
            ax.plot([xy[i, 0], xy[j, 0]], [xy[i, 1], xy[j, 1]], color=col, lw=1.7, alpha=alpha)

        ax.scatter(xy[:, 0], xy[:, 1], c= np.where(w_coord >= 0, PALETTE["amber"], PALETTE["ice"]), s=34, zorder=5)
        ax.set_aspect("equal", adjustable="datalim")
        ax.set_title(title, fontsize=10.0)
        ax.set_xlabel("Projected x_2d")
        ax.set_ylabel("Projected y_2d")

    # Bottom row spanning both columns: Morse watch-hand twitch waveform for "STAY" and "SOS"
    ax_m = fig.add_subplot(gs[1, :], facecolor=PALETTE["ax_bg"])
    ax_m.plot(
        stay_sig["t_s"],
        stay_sig["signal"] + 1.35,
        color=PALETTE["amber"],
        lw=2.2,
        label=f'Bookshelf message "STAY" ({stay_sig["total_units"]} ITU units = {stay_sig["total_duration_s"]:.2f} s)',
    )
    ax_m.fill_between(stay_sig["t_s"], 1.35, stay_sig["signal"] + 1.35, color=PALETTE["amber"], alpha=0.18)

    ax_m.plot(
        sos_sig["t_s"],
        sos_sig["signal"],
        color=PALETTE["ice"],
        lw=2.2,
        label=f'Reference ITU "SOS" ({sos_sig["total_units"]} ITU units = {sos_sig["total_duration_s"]:.2f} s)',
    )
    ax_m.fill_between(sos_sig["t_s"], 0.0, sos_sig["signal"], color=PALETTE["ice"], alpha=0.18)

    ax_m.set_yticks([0.5, 1.85])
    ax_m.set_yticklabels(['"SOS"', '"STAY"'])
    ax_m.set_xlabel(f"Watch second-hand signal time (s, 1 ITU dot unit = {stay_sig['unit_s']:.2f} s)")
    ax_m.set_title("Gravitational Morse Signal Across the Bulk: Bookshelf ('STAY') & Watch Second-Hand Timing")
    ax_m.legend(loc="upper right", fontsize=8.8)

    FIGURES.mkdir(parents=True, exist_ok=True)
    out = FIGURES / "ix_08_tesseract_morse.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    return out


def main() -> None:
    tess = tesseract_edges()
    rot = rotate4(tess["vertices"], a_xw=0.65, a_yw=0.40, a_zw=0.25)
    proj = project_4d_to_2d(rot["points"])
    stay_sig = watch_signal("STAY", unit_s=DEFAULT_MORSE_UNIT_S)
    sos_sig = watch_signal("SOS", unit_s=DEFAULT_MORSE_UNIT_S)
    out = _plot_tesseract_and_morse(tess, stay_sig, sos_sig)

    orig_edge_lengths = [
        float(np.linalg.norm(tess["vertices"][i] - tess["vertices"][j]))
        for i, j in tess["edges"]
    ]
    rot_edge_lengths = [
        float(np.linalg.norm(rot["points"][i] - rot["points"][j]))
        for i, j in tess["edges"]
    ]
    max_len_err = max(abs(a - b) for a, b in zip(orig_edge_lengths, rot_edge_lengths))

    print("=== IX-08: THE TESSERACT — 4-D HYPERCUBE PROJECTION & ITU MORSE WATCH SIGNAL ===")
    print("1. 4-D Hypercube (Tesseract) Topology & SO(4) Rotation Invariance:")
    print("   Concept                   : Bulk beings unfold Murph's bedroom timeline as a spatial axis.")
    print(f"   Vertices in {{-1, +1}}^4     : {tess['n_vertices']} vertices, each with 4-D radius ||v|| = {np.linalg.norm(tess['vertices'][0]):.4f}")
    print(f"   Edges (Hamming dist = 1)  : {tess['n_edges']} edges, each of Euclidean length = {orig_edge_lengths[0]:.4f}")
    print(f"   SO(4) rotation angles     : a_xw = {rot['a_xw']:.2f} rad, a_yw = {rot['a_yw']:.2f} rad, a_zw = {rot['a_zw']:.2f} rad")
    print(f"   Orthogonality check       : ||R^T R - I||_max = {np.max(np.abs(rot['rotation_matrix'].T @ rot['rotation_matrix'] - np.eye(4))):.2e}")
    print(f"   Length invariance         : max vertex norm error = {np.max(np.abs(rot['norms'] - 2.0)):.2e}, "
          f"max edge length error = {max_len_err:.2e}")
    print(f"   4D -> 3D -> 2D projection : d4 = {proj['d4']:.1f}, d3 = {proj['d3']:.1f}, "
          f"4-D depth scale range = [{np.min(proj['scale_4d']):.3f}, {np.max(proj['scale_4d']):.3f}]")
    print("")
    print('2. Worked Example — Bookshelf Message "STAY" & ITU Reference "SOS":')
    print("   ITU-R M.1677 timing rules : dot = 1, dash = 3, intra-char gap = 1, letter gap = 3, word gap = 7")
    print(f'   "STAY" Morse pattern      : S (...)  T (-)  A (.-)  Y (-.--)')
    print(f'   "STAY" ITU schedule       : {len(stay_sig["morse"])} intervals, {len(stay_sig["pulse_start_s"])} active pulses, '
          f'{stay_sig["total_units"]} total ITU units ({stay_sig["total_duration_s"]:.2f} s at {stay_sig["unit_s"]:.2f} s/unit)')
    print(f'   "STAY" pulse durations    : {np.array2string(stay_sig["pulse_duration_s"], precision=2, separator=", ")} s')
    print(f'   "STAY" twitch start times : {np.array2string(stay_sig["pulse_start_s"], precision=2, separator=", ")} s')
    print(f'   "SOS" ITU verification    : S (...)  O (---)  S (...) -> {sos_sig["total_units"]} ITU units '
          f'({len(sos_sig["pulse_start_s"])} pulses: 3 dots, 3 dashes, 3 dots)')
    print(f'   "SOS" twitch start times  : {np.array2string(sos_sig["pulse_start_s"], precision=2, separator=", ")} s')
    print("   Quantum data transmission : TARS translates horizon quantum telemetry into Morse for Murph's watch.")
    print(f"   Saved figure              : {out}")


if __name__ == "__main__":
    main()
