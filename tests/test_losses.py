"""Tests for the losses, with the worked examples from note 5.

Until losses.py is written, these are marked as expected failures
(NotImplementedError only); any other error still fails.
"""

import numpy as np
import pytest

from realised_vol import losses

pytestmark = pytest.mark.xfail(raises=NotImplementedError, strict=False)


def test_qlike_examples():
    # Note 5, section 5.2: proxy 1.0, forecasts 0.5 and 2.0
    got = losses.qlike(np.array([1.0, 1.0]), np.array([0.5, 2.0]))
    np.testing.assert_allclose(got, [1 - np.log(2), np.log(2) - 0.5])


def test_qlike_zero_when_exact_and_positive_otherwise():
    y = np.array([1e-4, 3e-4, 2e-4])
    assert np.allclose(losses.qlike(y, y), 0.0)
    assert (losses.qlike(y, y * 1.1) > 0).all()


def test_qlike_depends_only_on_the_ratio():
    a = losses.qlike(np.array([1e-4]), np.array([2e-4]))
    b = losses.qlike(np.array([1.0]), np.array([2.0]))
    assert a == pytest.approx(b)


@pytest.mark.parametrize("bad", [(0.0, 1.0), (1.0, 0.0), (-1.0, 1.0), (1.0, -1.0)])
def test_qlike_rejects_non_positive(bad):
    y, f = bad
    with pytest.raises(ValueError):
        losses.qlike(np.array([y]), np.array([f]))


def test_mse_examples():
    got = losses.mse(np.array([1.0, 1.0]), np.array([0.5, 2.0]))
    np.testing.assert_allclose(got, [0.25, 1.0])
