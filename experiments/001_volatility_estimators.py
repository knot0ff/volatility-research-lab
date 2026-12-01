import numpy as np


def generate_samples(
    sample_size: int,
    n_simulations: int,
    mu: float,
    sigma: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Generate samples."""
    return rng.normal(loc=mu, scale=sigma, size=(n_simulations, sample_size))


def compute_sample_statistics(
    samples: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Compute sample statistics."""
    sample_size = samples.shape[1]
    sample_means = np.mean(samples, axis=1)
    sample_vars = np.var(samples, axis=1, ddof=1)
    sample_biased_variance = (sample_size - 1) / sample_size * sample_vars
    sample_stds = np.sqrt(sample_vars)
    return sample_means, sample_vars, sample_biased_variance, sample_stds


def evaluate_estimator(estimates: np.ndarray, true_value: float) -> dict[str, float]:
    """Evaluate estimator."""
    es_mean = np.mean(estimates)
    bias = es_mean - true_value
    variance = np.var(estimates, ddof=1)
    mse = np.power(estimates - true_value, 2).mean()
    return {
        "mean": float(es_mean),
        "bias": float(bias),
        "variance": float(variance),
        "mse": float(mse),
    }


def run_experiment(
    sample_sizes: list[int],
    n_simulations: int = 10_000,
    mu: float = 0.0,
    sigma: float = 1.0,
    seed: int = 42,
):
    """Run experiment."""
    rng = np.random.default_rng(seed)
    results = {}
    for size in sample_sizes:
        samples = generate_samples(size, n_simulations, mu, sigma, rng)
        sample_means, sample_vars, sample_biased_variance, sample_stds = (
            compute_sample_statistics(samples)
        )
        results[size] = {
            "mean": evaluate_estimator(sample_means, mu),
            "unbiased_variance": evaluate_estimator(sample_vars, sigma**2),
            "biased_variance": evaluate_estimator(sample_biased_variance, sigma**2),
            "std": evaluate_estimator(sample_stds, sigma),
        }
    return results
