"""Reserving methods on a cumulative triangle held as a 10 x 10 array with NaN below the diagonal."""
import numpy as np

N = 10
KNOWN = np.add.outer(np.arange(N), np.arange(N)) < N       # accident year index + lag index


def upper(full):
    """Hide everything that had not happened by the valuation date."""
    return np.where(KNOWN, full, np.nan)


def latest(tri):
    return tri[np.arange(N), N - 1 - np.arange(N)]


def link_ratios(tri):
    """Volume-weighted development factors."""
    f = np.ones(N - 1)
    for k in range(N - 1):
        rows = slice(0, N - 1 - k)
        base = tri[rows, k].sum()
        if base <= 0:
            return None
        f[k] = tri[rows, k + 1].sum() / base
    return f if np.all(f > 0) else None


def to_ultimate(f, tail=1.0):
    """Factor from each accident year's latest lag to ultimate, oldest year first."""
    return np.append(np.cumprod(f[::-1])[::-1], 1.0)[::-1] * tail


def chain_ladder(tri, tail=1.0):
    f = link_ratios(tri)
    return None if f is None else latest(tri) * to_ultimate(f, tail)


def cape_cod(tri, premium, tail=1.0):
    """Bornhuetter-Ferguson with the prior loss ratio estimated from the data (Cape Cod)."""
    f = link_ratios(tri)
    if f is None:
        return None
    developed = 1 / to_ultimate(f, tail)
    prior = latest(tri).sum() / (premium * developed).sum()
    return latest(tri) + prior * premium * (1 - developed)


def mack(tri):
    """Mack (1993): chain-ladder ultimates and the standard error of the total reserve."""
    f = link_ratios(tri)
    if f is None:
        return None
    s2 = np.zeros(N - 1)
    for k in range(N - 2):
        c = tri[: N - 1 - k, k]
        if np.any(c <= 0):
            return None
        s2[k] = (c * (tri[: N - 1 - k, k + 1] / c - f[k]) ** 2).sum() / (N - 2 - k)
    s2[N - 2] = min(s2[N - 3] ** 2 / s2[N - 4], s2[N - 4], s2[N - 3]) if s2[N - 4] > 0 else 0
    full = tri.copy()
    for k in range(N - 1):
        rows = np.isnan(full[:, k + 1])
        full[rows, k + 1] = full[rows, k] * f[k]
    ult = full[:, -1]
    column = np.array([tri[: N - 1 - k, k].sum() for k in range(N - 1)])
    mse = 0.0
    for i in range(1, N):
        ks = np.arange(N - 1 - i, N - 1)
        a = s2[ks] / f[ks] ** 2
        with np.errstate(divide="ignore", invalid="ignore"):    # nothing paid yet: the error is undefined (NaN)
            mse += ult[i] ** 2 * (a * (1 / full[i, ks] + 1 / column[ks])).sum()
        mse += 2 * ult[i] * ult[i + 1:].sum() * (a / column[ks]).sum()    # shared parameter error
    return ult, np.sqrt(mse)


def odp_bootstrap(tri, sims, rng):
    """England and Verrall (2002) over-dispersed Poisson bootstrap. Returns simulated total reserves."""
    f = link_ratios(tri)
    back = np.append(np.cumprod((1 / f)[::-1])[::-1], 1.0)     # share of the latest value at each lag
    fitted_cum = np.full((N, N), np.nan)
    for i in range(N):
        j = N - 1 - i
        fitted_cum[i, : j + 1] = tri[i, j] * back[: j + 1] / back[j]
    inc = np.diff(np.nan_to_num(tri), axis=1, prepend=0)
    fit = np.diff(np.nan_to_num(fitted_cum), axis=1, prepend=0)
    size = np.sqrt(np.abs(fit))
    ok = KNOWN & (size > 0)
    # The first row's last cell and the last row's only cell are fitted exactly, so carry no information.
    ok[0, N - 1] = ok[N - 1, 0] = False
    r = (inc - fit)[ok] / size[ok]
    dof = KNOWN.sum() - (2 * N - 1)
    phi = (r ** 2).sum() / dof
    pool = r * np.sqrt(KNOWN.sum() / dof)
    pool = pool - pool.mean()
    draws = rng.choice(pool, size=(sims, N, N))
    star = np.where(KNOWN, fit + draws * size, 0).cumsum(axis=2)
    star = np.where(KNOWN, star, np.nan)
    total = np.zeros(sims)
    fs = np.ones((sims, N - 1))
    for k in range(N - 1):
        base = star[:, : N - 1 - k, k].sum(axis=1)
        fs[:, k] = star[:, : N - 1 - k, k + 1].sum(axis=1) / base
    current = star[:, np.arange(N), N - 1 - np.arange(N)]
    for i in range(1, N):
        c = current[:, i]
        for k in range(N - 1 - i, N - 1):
            step = c * (fs[:, k] - 1)
            mean = np.maximum(np.abs(step), 1e-9)
            total += np.sign(step) * rng.gamma(mean / phi, phi)     # process noise: mean m, variance phi*m
            c = c * fs[:, k]
    return total
