from pathlib import Path

import numpy as np

from cpc.color import D50, delta_e00, lab_to_xyz, paper_white_correct, xyz_to_lab

DATA = np.loadtxt(Path(__file__).parent / "sharma_ciede2000_testdata.txt")


def test_sharma_34_pairs():
    assert DATA.shape == (34, 7)
    de = delta_e00(DATA[:, :3], DATA[:, 3:6])
    np.testing.assert_allclose(np.round(de, 4), DATA[:, 6], atol=1e-4)


def test_symmetric_and_zero():
    de1 = delta_e00(DATA[:, :3], DATA[:, 3:6])
    de2 = delta_e00(DATA[:, 3:6], DATA[:, :3])
    np.testing.assert_allclose(de1, de2, atol=1e-10)
    assert np.all(delta_e00(DATA[:, :3], DATA[:, :3]) == 0)


def test_lab_xyz_roundtrip():
    rng = np.random.default_rng(0)
    lab = rng.uniform([1, -80, -80], [100, 80, 80], (1000, 3))
    np.testing.assert_allclose(xyz_to_lab(lab_to_xyz(lab)), lab, atol=1e-9)
    np.testing.assert_allclose(lab_to_xyz([100, 0, 0]), D50, atol=1e-12)


def test_paper_white_maps_white_to_white():
    ws, wt = np.array([95.0, 1.5, -6.0]), np.array([93.5, 2.5, -10.0])
    np.testing.assert_allclose(paper_white_correct(ws, ws, wt), wt, atol=1e-9)
    # identity when the two papers are equal
    lab = np.array([[50.0, 10, -20], [20, 0, 0]])
    np.testing.assert_allclose(paper_white_correct(lab, ws, ws), lab, atol=1e-9)


def test_matches_colour_science():
    colour = __import__("pytest").importorskip("colour")
    rng = np.random.default_rng(1)
    a = rng.uniform([0, -100, -100], [100, 100, 100], (5000, 3))
    b = a + rng.normal(0, 5, a.shape)
    np.testing.assert_allclose(delta_e00(a, b), colour.delta_E(a, b, method="CIE 2000"), atol=1e-8)
