import numpy as np
import pytest

from volatility_lab.data.returns import (
    annualized_volatility,
    log_returns,
    simple_returns,
)


@pytest.mark.parametrize(
    "price, expected_returns, is_log",
    [
        # Simple returns
        (np.array([100, 110, 121]), np.array([0.1, 0.1]), False),
        (np.array([100, 90, 81]), np.array([-0.1, -0.1]), False),
        (np.array([100, 100, 100]), np.array([0.0, 0.0]), False),
        (np.array([100, 110, 99]), np.array([0.1, -0.1]), False),
        (np.array([100, 200]), np.array([1.0]), False),
        (np.array([200, 100]), np.array([-0.5]), False),
        # Log returns
        (np.array([100, 110, 121]), np.array([0.0953101798, 0.0953101798]), True),
        (np.array([100, 90, 81]), np.array([-0.1053605157, -0.1053605157]), True),
        (np.array([100, 100, 100]), np.array([0.0, 0.0]), True),
        (np.array([100, 110, 99]), np.array([0.0953101798, -0.1053605157]), True),
        (np.array([100, 200]), np.array([0.6931471806]), True),
        (np.array([200, 100]), np.array([-0.6931471806]), True),
    ],
)
def test_returns(price: np.ndarray, expected_returns: np.ndarray, is_log: bool):
    if is_log:
        result = log_returns(price)
    else:
        result = simple_returns(price)
    np.testing.assert_array_almost_equal(result, expected_returns)


@pytest.mark.parametrize(
    "returns, expected_volatility",
    [
        (np.array([0.01, 0.01, 0.01]), 0.0),
        (np.array([0.0, 0.0, 0.0]), 0.0),
        (np.array([-0.01, 0.0, 0.01]), 0.1587450787),
        (np.array([-0.01, -0.02, -0.03]), 0.1587450787),
        (np.array([-0.02, 0.0, 0.02]), 0.3174901573),
    ],
)
def test_annualized_volatility(returns: np.ndarray, expected_volatility: float):
    result = annualized_volatility(returns)
    assert result == pytest.approx(expected_volatility)


@pytest.mark.parametrize(
    "prices",
    [
        pytest.param(np.array([]), id="empty-array"),
        pytest.param(np.array([100]), id="single-price"),
        pytest.param(np.array([100, 0, 110]), id="zero-price"),
        pytest.param(np.array([100, -90]), id="negative-price"),
        pytest.param(np.array([100, np.nan]), id="nan-price"),
        pytest.param(np.array([100, np.inf]), id="infinite-price"),
        pytest.param(np.array([[100, 110]]), id="invalid-dimension"),
        pytest.param(np.array([100 + 1j, 110]), id="complex-price"),
    ],
)
@pytest.mark.parametrize("returns_func", [simple_returns, log_returns])
def test_invalid_prices(prices, returns_func) -> None:
    """Verify that return functions reject invalid price arrays."""
    with pytest.raises(ValueError):
        returns_func(prices)


@pytest.mark.parametrize(
    "returns",
    [
        pytest.param(np.array([]), id="empty-array"),
        pytest.param(np.array([0.01]), id="single-return"),
        pytest.param(np.array([0.01, np.nan]), id="nan-return"),
        pytest.param(np.array([0.01, np.inf]), id="infinite-return"),
        pytest.param(np.array([[0.01, 0.02]]), id="invalid-dimension"),
        pytest.param(np.array([0.01 + 1j, 0.02]), id="complex-return"),
    ],
)
def test_invalid_returns(returns: np.ndarray) -> None:
    """Verify that volatility estimation rejects invalid returns."""
    with pytest.raises(ValueError):
        annualized_volatility(returns)


@pytest.mark.parametrize(
    "periods_per_year",
    [
        pytest.param(0, id="zero-periods"),
        pytest.param(-252, id="negative-periods"),
        pytest.param(2.5, id="non-integer-periods"),
        pytest.param("252", id="string-periods"),
        pytest.param(True, id="boolean-periods"),
    ],
)
def test_invalid_annualization_factor(periods_per_year) -> None:
    """Verify that the annualization factor is a positive integer."""
    returns = np.array([-0.01, 0.0, 0.01])

    with pytest.raises(ValueError):
        annualized_volatility(returns, periods_per_year)


@pytest.mark.parametrize("returns_func", [simple_returns, log_returns])
def test_returns_scale_invariance(returns_func) -> None:
    """Verify that returns are invariant under price rescaling."""
    prices = np.array([100.0, 110.0, 95.0, 120.0])

    np.testing.assert_allclose(
        returns_func(prices),
        returns_func(10.0 * prices),
        rtol=1e-10,
        atol=1e-12,
    )


def test_log_returns_additivity() -> None:
    """Verify the time additivity of logarithmic returns."""
    prices = np.array([100.0, 110.0, 95.0, 120.0])

    result = np.sum(log_returns(prices))
    expected = np.log(prices[-1] / prices[0])

    assert result == pytest.approx(expected)


def test_returns_consistency() -> None:
    """Verify the relationship between simple and log returns."""
    prices = np.array([100.0, 110.0, 95.0, 120.0])

    np.testing.assert_allclose(
        simple_returns(prices),
        np.expm1(log_returns(prices)),
        rtol=1e-10,
        atol=1e-12,
    )


@pytest.mark.parametrize("periods_per_year", [1, 4, 12, 52, 252])
def test_volatility_time_scaling(periods_per_year: int) -> None:
    """Verify the square-root-of-time scaling rule."""
    returns = np.array([-0.01, 0.0, 0.01])

    result = annualized_volatility(returns, periods_per_year)
    expected = 0.01 * np.sqrt(periods_per_year)

    assert result == pytest.approx(expected)
