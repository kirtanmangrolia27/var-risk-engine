import numpy as np
import pandas as pd
from risk import var as V


def test_parametric_matches_z():
    v, es = V.parametric(0.0, 0.01, 0.99)
    assert abs(v - 0.0232635) < 1e-6 and abs(es - 0.0266521) < 1e-6


def test_historical_on_uniform_grid():
    pnl = np.arange(-50, 50) / 1000.0        # 100 equally spaced outcomes
    v, es = V.historical(pnl, 0.95)
    assert 0.044 < v < 0.046 and es >= v


def test_component_var_sums_to_total():
    rng = np.random.default_rng(0)
    r = rng.standard_normal((1000, 3)) @ np.array([[0.01, 0, 0], [0.004, 0.008, 0], [0.002, 0.001, 0.005]])
    cov, w = np.cov(r.T), np.array([0.5, 0.3, 0.2])
    total, _ = V.parametric(0, np.sqrt(w @ cov @ w), 0.99)
    assert abs(V.component_var(cov, w)["component VaR"].sum() - total) < 1e-12


def test_monte_carlo_normal_close_to_parametric():
    cov = np.array([[1e-4, 2e-5], [2e-5, 4e-5]]); w = np.array([0.6, 0.4])
    mc, _ = V.monte_carlo(np.zeros(2), cov, w, 0.99, n=400_000)
    p, _ = V.parametric(0, np.sqrt(w @ cov @ w), 0.99)
    assert abs(mc / p - 1) < 0.02


def test_t_tails_fatter_in_es():
    cov = np.eye(2) * 1e-4; w = np.array([0.5, 0.5])
    _, es_n = V.monte_carlo(np.zeros(2), cov, w, 0.99)
    _, es_t = V.monte_carlo(np.zeros(2), cov, w, 0.99, dist="t")
    assert es_t > es_n


def test_kupiec_accepts_correct_rate_rejects_bad():
    assert V.kupiec_pof(10, 1000, 0.99)[1] > 0.5
    assert V.kupiec_pof(30, 1000, 0.99)[1] < 0.001


def test_traffic_light():
    assert [V.basel_traffic_light(x) for x in (4, 5, 10)] == ["green", "yellow", "red"]
