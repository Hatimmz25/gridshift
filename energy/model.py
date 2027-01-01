import numpy as np
import pandas as pd
from scipy.optimize import milp, Bounds, LinearConstraint

FIELDS = ["price_eur_kwh", "load_kwh", "solar_kwh"]


def example():
    h = np.arange(24)
    return pd.DataFrame(dict(zip(FIELDS, [
        np.select([h < 6, (h >= 17) & (h < 22), (h >= 11) & (h < 16)],
                  [.14, .42, .16], default=.26),
        .42 + .8*np.exp(-((h-8)/1.6)**2) + 1.6*np.exp(-((h-19)/2.2)**2),
        2.5*np.maximum(0, np.sin((h-6)*np.pi/12))
    ]))).round(3)


def solve(frame, capacity, power, efficiency):
    if len(frame) != 24 or not set(FIELDS).issubset(frame):
        raise ValueError("Supply 24 ordered rows with the sample headers.")
    p, load, solar = frame[FIELDS].to_numpy(dtype=float).T
    if not np.isfinite([p, load, solar]).all() or min(load.min(), solar.min()) < 0:
        raise ValueError("Use finite values and nonnegative demand and solar.")
    # Hourly blocks: grid imports, charge, discharge, end energy, curtailed PV, charge mode
    I = np.eye(24)
    Z = np.zeros_like(I)
    eta = np.sqrt(efficiency)
    start = capacity / 2
    delta = I - np.eye(24, k=-1)
    equations = np.block([[I, -I, I, Z, -I, Z],
                          [Z, -eta*I, I/eta, delta, Z, Z]])
    rhs = np.r_[load-solar, start, np.zeros(23)]
    modes = np.block([[Z, I, Z, Z, Z, -power*I],
                      [Z, Z, I, Z, Z, power*I]])
    upper = np.r_[load+power, np.full(48, power), np.full(24, capacity),
                  solar, np.ones(24)]
    lower = np.zeros(144)
    lower[95] = upper[95] = start
    result = milp(np.r_[p, np.zeros(120)], bounds=Bounds(lower, upper),
                  integrality=np.repeat([0, 0, 0, 0, 0, 1], 24),
                  constraints=[LinearConstraint(equations, rhs, rhs),
                               LinearConstraint(modes, -np.inf, np.repeat([0,power],24))],
                  options={"time_limit": 8, "mip_rel_gap": 1e-7})
    if not result.success:
        raise ValueError("No optimal schedule returned. Check the inputs or try smaller values.")
    grid, charge, discharge, stored, spill, _ = result.x.reshape(6, 24)
    return pd.DataFrame(dict(hour=np.arange(24), price_eur_kwh=p, load_kwh=load,
        solar_kwh=solar, base_kwh=np.maximum(load-solar, 0), grid_kwh=grid,
        charge_kwh=charge, discharge_kwh=discharge, stored_kwh=stored, unused_solar_kwh=spill))
