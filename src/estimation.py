"""SVD least squares, bounded nonlinear estimation and local uncertainty."""
import numpy as np
from scipy.optimize import least_squares
from .models import signals, electrical, faiman, lagged


def covariance(residual, design, transform=None):
    n, d = design.shape
    if n <= d:
        raise ValueError("Need more observations than unknowns.")
    _, s, vt = np.linalg.svd(design, full_matrices=False)
    if s[-1] <= np.finfo(float).eps * max(n, d) * s[0]:
        raise ValueError("Rank-deficient design or Jacobian.")
    sigma = np.linalg.norm(residual) / np.sqrt(n - d)
    cov = (vt.T * (sigma / s)**2) @ vt
    if transform is not None:
        cov = transform @ cov @ transform.T
    return dict(sigma=sigma, condition=s[0]/s[-1], singular=s, cov=cov,
                se=np.sqrt(np.diag(cov)))


def linear(g, t, y, weighted=False):
    x = g / 1000
    phi = np.column_stack([x, x * (t - 25)])
    # Relative standard deviation proportional to irradiance for the WLS drill.
    scale = x if weighted else np.ones_like(x)
    a, b = phi / scale[:, None], y / scale
    p, beta = np.linalg.lstsq(a, b, rcond=None)[0]
    if p <= 0:
        raise ValueError("Non-positive power scale.")
    D = np.array([[1., 0.], [-beta/p**2, 1/p]])
    info = covariance(a @ [p, beta] - b, a, D)
    return np.array([p, beta/p]), info


def solve(fun, start, lower, upper=np.inf):
    sol = least_squares(fun, start, bounds=(lower, upper), x_scale="jac",
                        ftol=1e-12, xtol=1e-12, gtol=1e-12)
    if not sol.success:
        raise RuntimeError(sol.message)
    return sol.x, covariance(sol.fun, sol.jac)


def fit(training, lab, weighted=False, no_wind=False, dynamic=True):
    g, t, air, w, y = signals(training)
    x = (g / 1000)[:, None]
    m1 = np.linalg.lstsq(x, y, rcond=None)[0]
    m2, info2 = linear(g, t, y, weighted)
    if m1[0] <= 0 or m2[1] >= 0:
        raise ValueError("Unexpected sign of an electrical coefficient.")
    # Wind ablation removes U1 from the free parameter vector.
    def expand(z):
        return np.r_[z, 0.] if no_wind else z
    def thermal_error(u):
        return faiman(g, air, w, *expand(u)) - t
    def joint_error(z):
        # No observed module temperature enters this residual.
        return electrical(g, faiman(g, air, w, *expand(z[2:])), *z[:2]) - y
    d = 3 if no_wind else 4
    low = [1e-8, -np.inf, 1e-8, 0][:d]
    high = [np.inf, -1e-10, np.inf, np.inf][:d]
    u, info_t = solve(thermal_error, lab[2:d], low[2:])
    joint, info_j = solve(joint_error, lab[:d], low, high)
    other, _ = solve(joint_error, [300., -.004, 25., 6.8][:d], low, high)
    info_j["alternative_start_fit"] = other
    params = {"M1": m1, "M2": m2, "M3": np.r_[m2, expand(u)],
              "Joint": expand(joint), "IEC": lab.copy()}
    info = {"M1": covariance(x @ m1-y, x), "M2": info2,
            "Thermal": info_t, "Joint": info_j}
    if dynamic:
        def lag_error(z):
            return lagged(training.index, g, air, w, *expand(z[:-1]), z[-1]) - t
        z, info["M3b_thermal"] = solve(lag_error, np.r_[u, 12000.0], [*low[2:], 1e-5])
        params["M3b"] = np.r_[m2, expand(z[:-1]), z[-1]]
    return params, info
