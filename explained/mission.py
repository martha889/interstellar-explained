"""Run the complete Interstellar mission physics walkthrough in chronological order.

Usage (from repository root):
  python explained/mission.py              # Run prologue + all 9 mission phases
  python explained/mission.py --no-intro   # Skip ix_00 relativity prologue, run flight phases only
  python explained/mission.py --list       # List all phases with timing and module names
  python explained/mission.py --only 05    # Run a single phase by number, short ID, or module name
"""
from __future__ import annotations

import argparse
import importlib
import sys
import traceback
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


@dataclass(frozen=True)
class PhaseSpec:
    idx: int
    short_id: str
    module_name: str
    is_intro: bool
    title: str
    cooper_time: str
    earth_time: str
    physics: str
    summary: str


PHASES: list[PhaseSpec] = [
    PhaseSpec(
        idx=0,
        short_id="ix_00",
        module_name="ix_00_relativity",
        is_intro=True,
        title="Prologue: Relativistic Clocks & Time Dilation",
        cooper_time="Reference benchmark",
        earth_time="dt/dtau from 1.0000 to 61,872",
        physics="Lorentz gamma, Kerr circular dilation, clock integration",
        summary=(
            "Special-relativistic kinematic speed dilation vs. general-relativistic gravitational "
            "dilation around Schwarzschild and near-extremal Kerr black holes; trapezoid clock integration."
        ),
    ),
    PhaseSpec(
        idx=1,
        short_id="ix_01",
        module_name="ix_01_launch",
        is_intro=False,
        title="Phase 1: Ranger Launch & LEO Rendezvous with Endurance",
        cooper_time="0 to 50.0 min",
        earth_time="0 to 50.0 min (dt/dtau = 1.0000)",
        physics="2-D gravity turn ascent, Clohessy-Wiltshire rendezvous",
        summary=(
            "Multi-stage gravity turn ascent from NASA silo to 400 km circular LEO; "
            "Clohessy-Wiltshire LVLH relative motion and terminal docking with the Endurance."
        ),
    ),
    PhaseSpec(
        idx=2,
        short_id="ix_02",
        module_name="ix_02_saturn_transfer",
        is_intro=False,
        title="Phase 2: Two Years to Saturn (Heliocentric Lambert Transfer)",
        cooper_time="0 to 2.00 years",
        earth_time="0 to 2.00 years (dt/dtau = 1.0000)",
        physics="Universal-variable Lambert solver, hyperbolic heliocentric transfer",
        summary=(
            "Universal-variable Lambert targeting for 2.00-year fast hyperbolic transfer from Earth "
            "(1.00 AU) past Mars to Saturn (9.58 AU); comparison with 6.09-year Hohmann minimum."
        ),
    ),
    PhaseSpec(
        idx=3,
        short_id="ix_03",
        module_name="ix_03_wormhole",
        is_intro=False,
        title="Phase 3: Through the Wormhole Near Saturn",
        cooper_time="tau = 2.00 yr (+10 min transit)",
        earth_time="t = 2.00 yr (+10 min transit)",
        physics="Ellis metric, light bending, exact lensing tables for the camera",
        summary=(
            "Ellis traversable wormhole embedding geometry, 10-minute proper-time throat transit, "
            "and logarithmic null geodesic deflection lensing across both universes."
        ),
    ),
    PhaseSpec(
        idx=4,
        short_id="ix_04",
        module_name="ix_04_gargantua",
        is_intro=False,
        title="Phase 4: The Gargantua System (Near-Extremal Kerr Black Hole)",
        cooper_time="tau ~ 2.00 yr to 2.02 yr",
        earth_time="t ~ 2.00 yr to 2.02 yr (dt/dtau = 1.0154 parked)",
        physics="Kerr horizon, photon orbit, ISCO, a Kerr light-ray tracer",
        summary=(
            "1e8 solar-mass Kerr black hole with spin 1 - 1.3e-14; strictly ordered radii; "
            "Miller's orbit just outside prograde ISCO; planetary orbit scales and accretion disk."
        ),
    ),
    PhaseSpec(
        idx=5,
        short_id="ix_05",
        module_name="ix_05_miller",
        is_intro=False,
        title="Phase 5: Miller's Planet Excursion & Extreme Time Dilation",
        cooper_time="tau: 13.1 d (6.5 d falls each way, 2.4 h on the surface)",
        earth_time="Delta-t: 23 y 4 mo 8 d (dt/dtau = 61,362)",
        physics="Kerr free fall, slingshots, general-relativistic tides, rocking planet",
        summary=(
            "6.5-day Kerr free falls each way joined by slingshots (0.08 c, 0.31 c); a 2.4 h surface stay "
            "solved for Romilly's 23 y 4 mo 8 d; the planet must be 8x Earth's density; rocking raises 1.2 km waves."
        ),
    ),
    PhaseSpec(
        idx=6,
        short_id="ix_06",
        module_name="ix_06_mann",
        is_intro=False,
        title="Phase 6: Mann's Planet — 68 RPM Spin Docking & Atmospheric Pullout",
        cooper_time="tau ~ 2.19 yr",
        earth_time="t ~ 25.38 yr (dt/dtau = 1.0394)",
        physics="Centripetal acceleration, PD spin-match docking, atmospheric pullout",
        summary=(
            "Endurance spin kinematics at 68 RPM (165.5 g at outer rim); PD controller spin "
            "synchronization and latch; dual-engine stratospheric pullout from Mann's atmosphere."
        ),
    ),
    PhaseSpec(
        idx=7,
        short_id="ix_07",
        module_name="ix_07_slingshot",
        is_intro=False,
        title="Phase 7: Gargantua Slingshot, Mass Shedding & Horizon Plunge",
        cooper_time="tau: 42 h fall + 6.7 h skim + 187 s plunge",
        earth_time="Delta-t: 51.00 years (dt/dtau up to 61,362)",
        physics="Kerr geodesics joined by slingshots, Tsiolkovsky mass shedding, horizon plunge",
        summary=(
            "A 42-hour free fall, a slingshot onto the critical orbit, a 6.7 h skim solved for 51 years; "
            "TARS and Cooper drop away; Cooper's finite-proper-time plunge across the event horizon."
        ),
    ),
    PhaseSpec(
        idx=8,
        short_id="ix_08",
        module_name="ix_08_tesseract",
        is_intro=False,
        title="Phase 8: Inside the Tesseract — 4-D Projection & Morse Watch Signal",
        cooper_time="tau ~ 2.20 yr (approx 55 min in tesseract)",
        earth_time="Undefined (outside classical spacetime)",
        physics="SO(4) hypercube rotation, 4D-to-2D projection, ITU Morse encoding",
        summary=(
            "16-vertex 4-D tesseract projection to 2-D under SO(4) rotation; ITU-R M.1677 Morse "
            "schedule generation for Murph's watch (bookshelf 'STAY' and quantum data telemetry)."
        ),
    ),
    PhaseSpec(
        idx=9,
        short_id="ix_09",
        module_name="ix_09_cooper_station",
        is_intro=False,
        title="Phase 9: Cooper Station — O'Neill Cylinder & Final Age Ledger",
        cooper_time="tau = 2.20 yr (Cooper biological age: 48.17 yr)",
        earth_time="t = 78.03 yr (Cooper calendar age: 124.0 yr)",
        physics="O'Neill cylinder spin gravity, relativistic mission age ledger",
        summary=(
            "Rotating O'Neill cylinder habitat (1.00 g at rim, 0.748 RPM); mission clock reconciliation; "
            "Cooper biological age 48.17 yr vs Earth calendar age 124.0 yr; Murph at 88.0 yr, Tom at 93.0 yr."
        ),
    ),
]


def print_banner(phase: PhaseSpec) -> None:
    """Print a mission-phase banner with Cooper/Earth timing and physics context."""
    bar = "=" * 78
    sub = "-" * 78
    print(f"\n{bar}")
    print(f"# [{phase.idx:02d}/09] {phase.title}")
    print(f"# {sub[2:]}")
    print(f"#   Cooper Time (tau) : {phase.cooper_time}")
    print(f"#   Earth Time (t)    : {phase.earth_time}")
    print(f"#   Physics Focus     : {phase.physics}")
    print(f"#   Python Module     : explained/{phase.module_name}.py")
    print(f"#   What's Happening  : {phase.summary}")
    print(f"{bar}\n")


def print_phase_list() -> None:
    """Print a table of all available prologue and mission phases."""
    print("Interstellar Physics Mission Walkthrough Phases:")
    print("=" * 100)
    print(f"{'#':<4} {'Short ID':<10} {'Module Name':<28} {'Cooper Time (tau)':<26} {'Earth Time (t)'}")
    print("-" * 100)
    for p in PHASES:
        tag = f"{p.idx:02d}"
        print(f"{tag:<4} {p.short_id:<10} {p.module_name:<28} {p.cooper_time:<26} {p.earth_time}")
    print("=" * 100)


def resolve_only_target(query: str) -> list[PhaseSpec]:
    """Match --only <module_name_or_number> against phase index, short_id, or module_name."""
    q = query.strip()
    if q.endswith(".py"):
        q = q[:-3]
    q_lower = q.lower()

    # Exact numeric match (e.g., '0', '5', '05', '9')
    if q.isdigit():
        idx_val = int(q)
        exact_num = [p for p in PHASES if p.idx == idx_val]
        if exact_num:
            return exact_num

    # Exact short_id or module_name match
    for p in PHASES:
        if q_lower in (p.short_id.lower(), p.module_name.lower()):
            return [p]

    # Matching with 'ix_' prefix or padded digits
    if q_lower.startswith("ix_"):
        sub = q_lower[3:]
        if sub.isdigit():
            idx_val = int(sub)
            exact_num = [p for p in PHASES if p.idx == idx_val]
            if exact_num:
                return exact_num

    # Prefix match on short_id or module_name
    prefix_matches = [
        p for p in PHASES
        if p.short_id.lower().startswith(q_lower) or p.module_name.lower().startswith(q_lower)
    ]
    if len(prefix_matches) == 1:
        return prefix_matches

    # Substring match on module_name
    substr_matches = [p for p in PHASES if q_lower in p.module_name.lower()]
    return substr_matches


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the Interstellar explained Python walkthroughs in mission order."
    )
    parser.add_argument(
        "--no-intro",
        action="store_true",
        help="Skip the ix_00 relativistic clocks prologue.",
    )
    parser.add_argument(
        "--only",
        metavar="MODULE_OR_NUM",
        help="Run only one phase (e.g., --only 05, --only ix_05, or --only miller).",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all prologue and mission phases and exit.",
    )
    args = parser.parse_args(argv)

    if args.list:
        print_phase_list()
        return 0

    if args.only:
        selected = resolve_only_target(args.only)
        if not selected:
            print(f"ERROR: Unknown phase '{args.only}'. Use --list to see valid phases.", file=sys.stderr)
            return 2
        if len(selected) > 1:
            names = ", ".join(p.module_name for p in selected)
            print(f"ERROR: Ambiguous phase '{args.only}' matches: {names}", file=sys.stderr)
            return 2
    else:
        selected = [p for p in PHASES if not (args.no_intro and p.is_intro)]

    failures: list[tuple[PhaseSpec, Exception]] = []

    for phase in selected:
        print_banner(phase)
        try:
            mod = importlib.import_module(phase.module_name)
            mod.main()
        except Exception as exc:  # noqa: BLE001
            failures.append((phase, exc))
            print(f"\n[ERROR] Phase {phase.module_name} failed with {type(exc).__name__}: {exc}", file=sys.stderr)
            traceback.print_exc()

    print("\n" + "=" * 78)
    if failures:
        print(f"MISSION WALKTHROUGH COMPLETED WITH {len(failures)} FAILURE(S):")
        for phase, exc in failures:
            print(f"  - [{phase.idx:02d}] {phase.module_name}: {type(exc).__name__}: {exc}")
        print("=" * 78)
        return 1

    print(f"MISSION WALKTHROUGH SUCCEEDED ({len(selected)}/{len(selected)} phase(s) completed, all figures saved).")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
