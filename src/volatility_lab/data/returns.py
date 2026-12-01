import numpy as np


def _validate_array(
    values: np.ndarray,
    *,
    strictly_positive: bool = False,
) -> np.ndarray:
    """
    Validate the input array and convert it to a float array.
    Parameters
    ----------
    values : np.ndarray
        A 1D array of values to validate.
    strictly_positive : bool, optional
        If True, the function will check that all values are strictly positive.
    Returns
    -------
    np.ndarray
        A validated 1D array of float values.
    """
    if values.ndim != 1:
        raise ValueError("Input must be a 1D array")
    if len(values) < 2:
        raise ValueError("Input array must contain at least two elements")
    if np.iscomplexobj(values):
        raise ValueError("Input array must be real")

    converted_values = values.astype(float, copy=False)

    if strictly_positive and np.any(converted_values <= 0):
        raise ValueError("Input array must be strictly positive")
    if not np.all(np.isfinite(converted_values)):
        raise ValueError("Input array must contain only finite values")

    return converted_values


def simple_returns(prices: np.ndarray) -> np.ndarray:
    """
    Calculate simple returns for a given array of prices.
    Parameters
    ----------
    prices : np.ndarray
        A 1D array of prices.
    Returns
    -------
    np.ndarray
        A 1D array of simple returns.
    """
    prices = _validate_array(prices, strictly_positive=True)
    return (prices[1:] - prices[:-1]) / prices[:-1]


def log_returns(prices: np.ndarray) -> np.ndarray:
    """
    Calculate log returns for a given array of prices.
    Parameters
    ----------
    prices : np.ndarray
        A 1D array of prices.
    Returns
    -------
    np.ndarray
        A 1D array of log returns.
    """
    prices = _validate_array(prices, strictly_positive=True)
    return np.log(prices[1:] / prices[:-1])


def annualized_volatility(returns: np.ndarray, periods_per_year: int = 252) -> float:
    """
    Calculate the annualized volatility of a given array of returns.
    Parameters
    ----------
    returns : np.ndarray
        A 1D array of returns.
    periods_per_year : int, optional
        The number of periods in a year (default is 252 for daily returns).
    Returns
    -------
    float
        The annualized volatility of the returns.
    """
    if (
        not isinstance(periods_per_year, (int, np.integer))
        or periods_per_year <= 0
        or isinstance(periods_per_year, bool)
    ):
        raise ValueError("periods_per_year must be a positive integer")
    returns = _validate_array(returns)
    annualized_variance = periods_per_year * np.var(returns, ddof=1)
    return float(np.sqrt(annualized_variance))
