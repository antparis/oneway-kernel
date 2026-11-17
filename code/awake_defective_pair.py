#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
awake_defective_pair.py -- eml* "awake systems" campaign.

Question: can a ROBUST (non-fine-tuned) awake mechanism force a DEFECTIVE, non-removable
ONE-WAY coupling BETWEEN OPPOSITE WINDINGS (+l, -l), that also survives the reality filter
(i.e. is NOT conjugate-paired / real-trapped)?

TWO GATES PER MODEL (a candidate is target-type iff BOTH pass):

  GATE A -- robust defectiveness (dynamical-matrix level, template = registry #020):
    A1 phase rigidity r = |<L|R>| / (||L|| ||R||) -> 0  (self-orthogonality at EP)
    A2 secular growth: ||exp((M-lam*I)t) v0|| ~ linear in t  (Jordan signature, NOT eigvec)
    A3 NOT erasable by a legitimate similarity S = diag(s, 1/s) (imaginary gauge):
       Hatano-Nelson decoy -> some real s makes M normal (removable); true Jordan -> none.
    Negative controls that MUST kill A: Hermitian; off-point; distinct-diagonal triangular
    (M1); off-tongue (M2).

  GATE B -- relaxed reality (spatial-field level, template = certify_genuine v2 idea):
    Reconstruct the LOCKED field weights (u, v) from the defective (generalized) eigenvector,
    build the spatial field with the model's actual windings, then:
    B1 not mono-needle: both weights non-negligible (one-way that fully silences a mode
       leaves a single holomorphic needle -> holomorphic wall, no chimera);
    B2 not real-trapped: full_conj (z<->zbar, I->-I) is NOT invariant
       (conjugate-paired anomalous coupling => real-trapped => Majorana-type wall);
    B3 scale-dependent winding: REQUIRES distinct radial profiles u(r), v(r). A bare 2x2 has
       constant weights => winding is scale-FIXED. This sub-test is therefore DELEGATED to the
       physical carrier M3 (BEC vortex-splitting BdG, distinct radial profiles). Reported, not
       forced, here.

STATUS: [HEURISTIQUE sandbox] until executed on Anthony's machine AND the emitted locked-field
formula is certified by judge_v2.py / verify_exact.py (exact Wirtinger d/dzbar). PySR/marker
is never a verdict. This file computes dynamical-matrix + structural diagnostics only.
"""

import numpy as np
import sympy as sp

np.random.seed(0)
TOL = 1e-9


# ============================================================================
# GATE A primitives
# ============================================================================
def eig_pair(M):
    """Right/left eigenvectors of M, paired by eigenvalue proximity.
    Returns (eigvals, R[:,k] right, L[:,k] left) with L^H M = lam L^H."""
    wR, VR = np.linalg.eig(M)
    wL, VL = np.linalg.eig(M.conj().T)          # eigvecs of M^H -> left eigvecs of M
    # pair each right eigval with the closest conj(left eigval)
    order = []
    used = set()
    for i in range(len(wR)):
        j = min((k for k in range(len(wL)) if k not in used),
                key=lambda k: abs(wR[i] - np.conj(wL[k])))
        order.append(j); used.add(j)
    L = VL[:, order]
    return wR, VR, L


def phase_rigidity(M):
    """r_n = |<L_n|R_n>| / (||L_n|| ||R_n||) for each mode; return min over modes.
    r -> 0 at an exceptional point (left/right eigenvectors become orthogonal)."""
    w, R, L = eig_pair(M)
    rs = []
    for n in range(M.shape[0]):
        num = abs(np.vdot(L[:, n], R[:, n]))
        den = np.linalg.norm(L[:, n]) * np.linalg.norm(R[:, n])
        rs.append(num / den if den > 0 else 0.0)
    return float(min(rs)), np.array(rs)


def defective(M, tol=1e-6):
    """True if eigenvector matrix is (near-)singular => coalescence (defective)."""
    _, R, _ = eig_pair(M)
    return np.linalg.cond(R) > 1.0 / tol


def secular_slope(M, tsteps=4000, tmax=None):
    """Integrate y' = (M - lam*I) y with lam = mean eigenvalue (remove common drift).
    At an order-2 EP the norm grows ~ linearly in t. Return (slope, R2) of ||y|| vs t
    over the late window (fit the linear tail)."""
    w, _, _ = eig_pair(M)
    lam = np.mean(w)
    A = M - lam * np.eye(M.shape[0])
    if tmax is None:
        tmax = 20.0
    ts = np.linspace(0, tmax, tsteps)
    v0 = np.array([1.0 + 0j, 1.0 + 0j]); v0 /= np.linalg.norm(v0)
    # matrix exponential propagation (small 2x2, closed & stable enough)
    from scipy.linalg import expm  # local import; scipy present in sandbox
    norms = np.array([np.linalg.norm(expm(A * t) @ v0) for t in ts])
    # fit the last 40% (tail), linear model norms ~ a*t + b
    m = ts > 0.6 * tmax
    x, y = ts[m], norms[m]
    a, b = np.polyfit(x, y, 1)
    yhat = a * x + b
    ss_res = np.sum((y - yhat) ** 2); ss_tot = np.sum((y - y.mean()) ** 2)
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0
    return float(a), float(r2)


def erasable_by_gauge(M):
    """Imaginary-gauge similarity S=diag(s,1/s), real s>0. If some s makes M NORMAL
    (||[Mg,Mg^H]|| -> 0 relative to ||M||^2), the asymmetry is a Hatano-Nelson decoy
    (removable). A true defective Jordan block is NEVER similar to a normal matrix by any
    FINITE similarity -> not erasable; the s->inf 'decoupling' limit is singular and illicit.
    Guard: if defective, return not-erasable. Otherwise minimize over BOUNDED x=log(s) and
    require the optimum to be INTERIOR (HN needs a finite O(1) s; a spurious hit runs to the
    boundary). Returns (erasable_bool, best_s, min_normality_relative)."""
    if defective(M):
        return (False, 1.0, float('inf'))
    from scipy.optimize import minimize_scalar
    scale = np.linalg.norm(M) ** 2 + 1e-30
    XB = 6.0

    def cost(x):
        s = np.exp(x)
        S = np.diag([s, 1 / s]); Si = np.diag([1 / s, s])
        Mg = S @ M @ Si
        comm = Mg @ Mg.conj().T - Mg.conj().T @ Mg
        return np.linalg.norm(comm) / scale

    res = minimize_scalar(cost, bounds=(-XB, XB), method="bounded",
                          options={"xatol": 1e-10})
    interior = abs(res.x) < XB - 0.1
    return (res.fun < 1e-8 and interior, float(np.exp(res.x)), float(res.fun))


def gateA(M, label):
    r, rs = phase_rigidity(M)
    defe = defective(M)
    slope, r2 = secular_slope(M)
    eras, s_best, normmin = erasable_by_gauge(M)
    passA = defe and (r < 1e-4) and (slope > 1e-3) and (r2 > 0.99) and (not eras)
    print(f"  [GATE A] {label}")
    print(f"    phase_rigidity r_min = {r:.3e}   (target: -> 0)")
    print(f"    defective(cond R)    = {defe}")
    print(f"    secular slope        = {slope:.3e}  R2 = {r2:.4f}   (target: slope>0, R2~1)")
    print(f"    erasable by gauge    = {eras}  (best s={s_best:.3f}, ||[M,MH]||min={normmin:.2e})")
    print(f"    => GATE A: {'PASS' if passA else 'FAIL'}")
    return passA


# ============================================================================
# GATE B primitives (structural reality filter on the locked field)
# ============================================================================
z, zb = sp.symbols('z zb')          # independent holo / anti coordinates
I = sp.I


def full_conj(expr):
    """Project full_conj: swap z<->zb AND I->-I. real-trapped iff full_conj(f)==f."""
    tmp = sp.Symbol('__tmp__')
    e = expr.subs(z, tmp).subs(zb, z).subs(tmp, zb)   # swap z<->zb
    e = e.subs(I, -I)                                  # I -> -I on explicit coefficients
    return sp.expand(e)


def _chop(c, tol=1e-9):
    re = 0.0 if abs(c.real) < tol else c.real
    im = 0.0 if abs(c.imag) < tol else c.imag
    return complex(re, im)


def locked_weights(M):
    """Weights (u,v) of the dominant (defective) direction: the eigenvector of M
    associated with the coalescing eigenvalue (image of the nilpotent part)."""
    w, R, _ = eig_pair(M)
    # dominant = largest real part (the surviving/growing direction)
    k = int(np.argmax(w.real))
    vecs = R[:, k]
    vecs = vecs / (vecs[np.argmax(np.abs(vecs))])     # normalize to leading comp
    return _chop(complex(vecs[0])), _chop(complex(vecs[1]))


def reality_verdict(f):
    """real-trapped MODULO GLOBAL PHASE: mirror-locked iff full_conj(f) = c*f with
    c a CONSTANT of unit modulus. (full_conj(f)=+f => real; =-f => i*real; both walls.)
    Fixes the phase blind-spot: z-zb gave full_conj=-f and was wrongly passed before."""
    f = sp.expand(f)
    if f == 0:
        return True, "zero field"
    g = full_conj(f)
    ratio = sp.simplify(g / f)
    if ratio.free_symbols & {z, zb}:
        return False, "not real-trapped (ratio depends on z/zb)"
    c = complex(ratio)
    if abs(abs(c) - 1.0) < 1e-6:
        return True, f"real-trapped up to global phase (full_conj = ({c:.3g})*f)"
    return False, f"proportional, |c|={abs(c):.3g} (not a phase)"


def gateB(M, label, l_plus, l_minus, anomalous):
    """Build the locked spatial field with the model's actual windings and run B1,B2.
    anomalous=True  -> parametric a+ <-> a-^dagger : the -l component enters CONJUGATED
                       f = u * z**l_plus + conj(v) * zb**l_minus
    anomalous=False -> normal dissipative a1 <-> a2 : both direct
                       f = u * z**l_plus + v * zb**l_minus
    """
    u, v = locked_weights(M)
    U, V = sp.nsimplify(sp.Float(u.real), rational=False) + I * sp.Float(u.imag), \
           sp.nsimplify(sp.Float(v.real), rational=False) + I * sp.Float(v.imag)
    if anomalous:
        f = U * z**l_plus + sp.conjugate(V) * zb**l_minus
    else:
        f = U * z**l_plus + V * zb**l_minus
    f = sp.expand(f)

    # B1 mono-needle?
    au, av = abs(u), abs(v)
    mono = (min(au, av) / max(au, av)) < 1e-3
    # B2 real-trapped (modulo global phase)?
    real_trapped, why = reality_verdict(f)

    passB_partial = (not mono) and (not real_trapped)
    print(f"  [GATE B] {label}")
    print(f"    locked weights |u|,|v| = {au:.3e}, {av:.3e}")
    print(f"    B1 mono-needle         = {mono}   (target: False)")
    print(f"    B2 real-trapped        = {real_trapped}   (target: False)  [{why}]")
    print(f"    locked field f(z,zb)   = {f}")
    print(f"    B3 scale-winding       = DELEGATED to M3 (needs radial profiles u(r)!=v(r))")
    print(f"    => GATE B (B1&B2): {'PASS' if passB_partial else 'FAIL'}  [B3 pending carrier]")
    return passB_partial, f


# ============================================================================
# MODEL 1 -- Metelmann-Clerk reservoir directionality on a (+l,-l) pair
# ============================================================================
def M_metelmann_clerk(D1, D2, k1, k2, G, eta, J, phi, theta):
    """Mean-field dynamical matrix, frame of equal bare frequencies.
    Directionality (a2->a1 entry cancels): J e^{i phi} = -i (G/2) eta e^{-i theta}
      i.e. |J| = G*eta/2 and phi - (-theta) = pi/2.
    Jordan (true EP) ALSO needs equal diagonal: D1=D2 and k1 = k2 + G(eta^2-1)."""
    m11 = -1j * D1 - (k1 + G) / 2
    m22 = -1j * D2 - (k2 + G * eta**2) / 2
    m12 = -1j * J * np.exp(1j * phi) - (G / 2) * eta * np.exp(-1j * theta)
    m21 = -1j * J * np.exp(-1j * phi) - (G / 2) * eta * np.exp(1j * theta)
    return np.array([[m11, m12], [m21, m22]], dtype=complex)


# ============================================================================
# MODEL 2 -- parametric / Krein collision on (a+, a-^dagger)
# ============================================================================
def M_krein(delta, lam, k):
    """Bogoliubov dynamical matrix on (a+, a-^dagger).
    Eigenvalues -k/2 +- sqrt(|lam|^2 - delta^2); order-2 EP on the tongue |lam|=|delta|.
    lam couples a+ to the CONJUGATE a-^dagger (anomalous)."""
    return np.array([[-1j * delta - k / 2, -1j * lam],
                     [1j * np.conj(lam),  1j * delta - k / 2]], dtype=complex)


# ============================================================================
# MAIN
# ============================================================================
def main():
    print("=" * 74)
    print("awake_defective_pair.py  -- [HEURISTIQUE sandbox] -- machine+judge arbitrate")
    print("=" * 74)

    # ---------------- MODEL 1 ----------------
    print("\nMODEL 1  Metelmann-Clerk directional (+l,-l), l_plus=+1, l_minus=-1")
    G, eta, theta = 1.0, 0.8, 0.3
    J = G * eta / 2.0
    phi = -theta + np.pi / 2         # directionality phase condition
    # (a) TARGET: directional AND equal diagonal -> Jordan
    k2 = 0.5
    k1 = k2 + G * (eta**2 - 1)        # equal-diagonal condition
    M1t = M_metelmann_clerk(0.0, 0.0, k1, k2, G, eta, J, phi, theta)
    A1 = gateA(M1t, "M1 target (directional + equal diagonal)")
    B1, f1 = gateB(M1t, "M1 target", l_plus=1, l_minus=1, anomalous=False)
    # control: distinct-diagonal triangular (decoy)
    print("  -- control: distinct-diagonal triangular (must FAIL A) --")
    M1c = M_metelmann_clerk(0.0, 0.9, 0.2, 0.7, G, eta, J, phi, theta)
    gateA(M1c, "M1 distinct-diagonal")
    # control: Hermitian (must FAIL A)
    print("  -- control: Hermitian coupling (must FAIL A) --")
    MH = np.array([[-0.3, 0.4], [0.4, -0.3]], dtype=complex)
    gateA(MH, "Hermitian")
    # control: Hatano-Nelson decoy (asymmetric REAL, diagonalizable) -> must be ERASABLE
    print("  -- control: Hatano-Nelson decoy (must be erasable=True) --")
    MHN = np.array([[-0.5, 0.9], [0.2, -0.5]], dtype=complex)
    gateA(MHN, "Hatano-Nelson")

    # ---------------- MODEL 2 ----------------
    print("\nMODEL 2  parametric/Krein on (a+, a-^dagger), l_plus=+1, l_minus=-1")
    # (a) TARGET: on the tongue |lam|=|delta|, no damping -> order-2 EP
    delta, lam, k = 1.0, 1.0, 0.0
    M2t = M_krein(delta, lam, k)
    A2 = gateA(M2t, "M2 target (on tongue |lam|=|delta|)")
    B2, f2 = gateB(M2t, "M2 target", l_plus=1, l_minus=1, anomalous=True)
    # control: off-tongue (must FAIL A)
    print("  -- control: off-tongue |lam|!=|delta| (must FAIL A) --")
    gateA(M_krein(1.0, 0.4, 0.0), "M2 off-tongue")
    # control: unequal damping on the tongue (destroys the EP)
    print("  -- control: unequal damping (asserted to destroy EP) --")
    Mdamp = np.array([[-1j * delta - 0.10, -1j * lam],
                      [1j * np.conj(lam),  1j * delta - 0.35]], dtype=complex)
    gateA(Mdamp, "M2 unequal damping")

    # ---------------- verdicts ----------------
    print("\n" + "=" * 74)
    print("SANDBOX VERDICTS  (candidate iff GATE A and GATE B both PASS)")
    print(f"  M1 (dissipative directional): A={A1}  B(B1&B2)={B1}")
    print(f"  M2 (parametric/Krein):        A={A2}  B(B1&B2)={B2}")
    print("  B3 (scale-inverting winding) pending physical carrier M3 (BEC BdG).")
    print("  Emit locked fields to judge_v2.py on machine:")
    print(f"    f_M1 = {f1}")
    print(f"    f_M2 = {f2}")
    print("=" * 74)
    print("REMINDER: sandbox only. Nothing is ESTABLISHED until machine + SymPy judge.")


if __name__ == "__main__":
    main()
