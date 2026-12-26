"""Regression tests for judge_v2.certify_genuine and the mirror-ratio readouts.

Run: python3 test_judge_regressions.py   (exit 1 on failure)"""
import numpy as np

import judge_v2 as J
import protocol_realistic_noise as noise
import protocol_time_domain_sim as sim

z, zbar = J.z, J.zbar


def verdict(expr, radii):
    return J.certify_genuine(expr, radii=radii)[0]


def test_high_modes_do_not_fold_onto_negative_ones():
    # Modes 255 and 252 only: on a 256-point grid they alias to -1 and -4.
    assert verdict(z**255 + z**254 * zbar**2, (0.99, 1.01)) != "GENUINE"


def test_true_negative_modes_are_still_seen():
    assert verdict(z**2 + zbar, (2.4, 0.3)) == "GENUINE"
    assert verdict(z**300 + zbar, (0.99, 1.01)) == "GENUINE"


def test_unmeasurable_harmonics_are_undecided():
    a = J.sp.Symbol("a")
    assert J._neg_harmonic(J.sp.exp(a * zbar) + z, [0.5, 1.0]) is None


def test_dark_signal_is_undecided_not_mirror_free():
    t = np.linspace(1e-3, sim.TMAX, sim.NT)
    assert np.isnan(sim.mirror_energy_ratio(t, np.zeros(t.size, complex)))
    assert np.isnan(noise.mirror_ratio(np.zeros(noise.t.size, complex)))


if __name__ == "__main__":
    for name, test in sorted(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok ", name)
