from __future__ import annotations

import numpy as np
import pytest

import ix_08_tesseract as ix08


def test_tesseract_vertices_and_edges() -> None:
    tess = ix08.tesseract_edges()
    verts = tess["vertices"]
    edges = tess["edges"]

    assert verts.shape == (16, 4)
    assert len(edges) == 32
    # All 16 vertices are distinct and lie in {-1, +1}^4
    assert len({tuple(v) for v in verts}) == 16
    assert set(np.unique(verts)) == {-1.0, 1.0}

    # Each edge connects two vertices at Euclidean distance 2.0 (Hamming distance 1)
    for i, j in edges:
        assert 0 <= i < j < 16
        dist = float(np.linalg.norm(verts[i] - verts[j]))
        assert dist == pytest.approx(2.0, abs=1e-12)


def test_rotate4_preserves_lengths_and_projection() -> None:
    tess = ix08.tesseract_edges()
    verts = tess["vertices"]
    edges = tess["edges"]

    rot = ix08.rotate4(verts, a_xw=0.73, a_yw=-0.41, a_zw=1.12)
    rot_pts = rot["points"]
    assert rot_pts.shape == (16, 4)

    # Vertex norms and pairwise edge lengths are preserved by SO(4) rotation
    orig_norms = np.linalg.norm(verts, axis=1)
    new_norms = np.linalg.norm(rot_pts, axis=1)
    np.testing.assert_allclose(new_norms, orig_norms, rtol=1e-12, atol=1e-12)

    for i, j in edges:
        d_orig = float(np.linalg.norm(verts[i] - verts[j]))
        d_rot = float(np.linalg.norm(rot_pts[i] - rot_pts[j]))
        assert d_rot == pytest.approx(d_orig, rel=1e-12, abs=1e-12)

    proj = ix08.project_4d_to_2d(rot_pts, d4=3.2, d3=4.0)
    assert proj["xy"].shape == (16, 2)
    assert np.all(np.isfinite(proj["xy"]))


def test_morse_sos_and_stay_timing() -> None:
    sos = ix08.morse("SOS")
    expected_sos = [
        # S (...)
        (True, 1), (False, 1), (True, 1), (False, 1), (True, 1),
        # letter gap
        (False, 3),
        # O (---)
        (True, 3), (False, 1), (True, 3), (False, 1), (True, 3),
        # letter gap
        (False, 3),
        # S (...)
        (True, 1), (False, 1), (True, 1), (False, 1), (True, 1),
    ]
    assert sos == expected_sos
    assert sum(u for _, u in sos) == 27

    stay = ix08.morse("STAY")
    # S (5) + gap (3) + T (3) + gap (3) + A (5) + gap (3) + Y (13) = 35 ITU units
    assert sum(u for _, u in stay) == 35
    on_units = [u for on, u in stay if on]
    assert on_units == [1, 1, 1, 3, 1, 3, 3, 1, 3, 3]

    sig = ix08.watch_signal("STAY", unit_s=0.5)
    assert sig["total_units"] == 35
    assert sig["total_duration_s"] == pytest.approx(17.5)
    assert len(sig["pulse_start_s"]) == 10
