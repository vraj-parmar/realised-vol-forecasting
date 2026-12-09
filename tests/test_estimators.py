"""Tests for the realised measures. Expected values were worked out by hand
from the examples in docs/learning/02-realised-measures.md (in decimals).
"""

import numpy as np
import pytest

from realised_vol import estimators as est

# Section 2.1 example: +0.4%, -0.3%, +0.5%, -0.6%, +0.2%, -0.2%
SWINGS = np.array([0.004, -0.003, 0.005, -0.006, 0.002, -0.002])
# Section 2.4 example: small moves and one jump of 2%
JUMPY = np.array([0.001, -0.001, 0.001, 0.02, -0.001, 0.001])


def test_realised_variance():
    assert est.realised_variance(SWINGS) == pytest.approx(9.4e-5)


def test_realised_variance_captures_moves_that_cancel():
    assert SWINGS.sum() == pytest.approx(0.0, abs=1e-15)
    assert est.realised_variance(SWINGS) > 0


def test_semivariances_add_up_to_rv():
    neg, pos = est.semivariances(SWINGS)
    assert neg == pytest.approx(4.9e-5)
    assert pos == pytest.approx(4.5e-5)
    assert neg + pos == pytest.approx(est.realised_variance(SWINGS))


def test_semivariances_ignore_zero_returns():
    neg, pos = est.semivariances(np.array([0.0, 0.002, -0.001, 0.0]))
    assert neg == pytest.approx(1e-6)
    assert pos == pytest.approx(4e-6)


def test_bipower_variation_jump_example():
    # pairs: 1e-6, 1e-6, 2e-5, 2e-5, 1e-6 -> 4.3e-5; times pi/2
    assert est.bipower_variation(JUMPY) == pytest.approx(np.pi / 2 * 4.3e-5)


def test_jump_split_jump_example():
    rv = est.realised_variance(JUMPY)
    bv = est.bipower_variation(JUMPY)
    c, j = est.jump_split(rv, bv)
    assert rv == pytest.approx(4.05e-4)
    assert j == pytest.approx(4.05e-4 - np.pi / 2 * 4.3e-5)
    assert c == pytest.approx(np.pi / 2 * 4.3e-5)
    assert c + j == pytest.approx(rv)


def test_jump_split_never_negative():
    c, j = est.jump_split(1e-4, 1.2e-4)  # BV above RV happens by chance
    assert j == 0.0
    assert c == pytest.approx(1e-4)


def test_jump_split_nan():
    c, j = est.jump_split(np.nan, 1e-4)
    assert np.isnan(c) and np.isnan(j)


def test_bv_matches_rv_without_jumps_on_average():
    # Many days of pure normal returns: average BV close to average RV.
    rng = np.random.default_rng(1)
    days = rng.normal(0, 0.001, size=(2000, 78))
    rv = np.mean([est.realised_variance(d) for d in days])
    bv = np.mean([est.bipower_variation(d) for d in days])
    assert bv / rv == pytest.approx(1.0, abs=0.02)


@pytest.mark.parametrize("name", ["realised_variance", "bipower_variation"])
def test_empty_gives_nan(name):
    assert np.isnan(getattr(est, name)(np.array([])))


def test_bipower_single_return_is_nan():
    assert np.isnan(est.bipower_variation(np.array([0.01])))


def test_nan_input_gives_nan():
    bad = np.array([0.001, np.nan, 0.002])
    assert np.isnan(est.realised_variance(bad))
    assert np.isnan(est.bipower_variation(bad))
    assert all(np.isnan(x) for x in est.semivariances(bad))


# --------------------------------------------------------------------------
# aggregate_returns and subsampled_rv: the docstring example (in 0.001 units)
# --------------------------------------------------------------------------

ONE_TO_SIX = np.arange(1, 7) * 1e-3


@pytest.mark.parametrize(
    ("offset", "expected"),
    [(0, [6, 15]), (1, [1, 9, 11]), (2, [3, 12, 6])],
)
def test_aggregate_returns_offsets(offset, expected):
    got = est.aggregate_returns(ONE_TO_SIX, 3, offset)
    np.testing.assert_allclose(got, np.array(expected) * 1e-3)


def test_aggregate_returns_uneven_last_block():
    got = est.aggregate_returns(ONE_TO_SIX, 4, 0)
    np.testing.assert_allclose(got, np.array([10, 11]) * 1e-3)


def test_aggregate_returns_matches_coarser_grid():
    # Summing 1-minute returns in blocks of 5 = returns on the 5-minute grid.
    rng = np.random.default_rng(2)
    r1 = rng.normal(0, 1e-4, 390)
    logp = np.concatenate([[0.0], np.cumsum(r1)])
    r5 = np.diff(logp[::5])
    np.testing.assert_allclose(est.aggregate_returns(r1, 5), r5, atol=1e-15)


@pytest.mark.parametrize("bad", [(0, 0), (3, 3), (3, -1)])
def test_aggregate_returns_rejects_bad_arguments(bad):
    delta, offset = bad
    with pytest.raises(ValueError):
        est.aggregate_returns(ONE_TO_SIX, delta, offset)


def test_subsampled_rv_example():
    # offsets 0, 1, 2 give RV 2.61e-4, 2.03e-4, 1.89e-4
    assert est.subsampled_rv(ONE_TO_SIX, 3) == pytest.approx(
        (2.61e-4 + 2.03e-4 + 1.89e-4) / 3
    )


def test_subsampled_rv_delta_one_is_rv():
    assert est.subsampled_rv(SWINGS, 1) == pytest.approx(est.realised_variance(SWINGS))


def test_aggregate_returns_always_sums_to_the_day():
    rng = np.random.default_rng(3)
    r1 = rng.normal(0, 1e-4, 390)
    for delta in (2, 5, 7, 30):
        for offset in range(delta):
            agg = est.aggregate_returns(r1, delta, offset)
            assert agg.sum() == pytest.approx(r1.sum(), abs=1e-15)


def test_aggregate_returns_on_early_close_session():
    r1 = np.ones(210) * 1e-4
    got = est.aggregate_returns(r1, 13)  # 210 = 16 * 13 + 2
    assert len(got) == 17
    assert got[-1] == pytest.approx(2e-4)
