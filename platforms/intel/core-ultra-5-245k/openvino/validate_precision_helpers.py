"""Dependency-light numerical checks; does not substitute for OpenVINO smoke tests."""
import numpy as np
from precision_benchmark import bf16_round, metrics


def main():
    a = np.array([1.0, 1.00390625, 1.01171875, -1.00390625], dtype=np.float32)
    expected = np.array([1.0, 1.0, 1.015625, -1.0], dtype=np.float32)
    np.testing.assert_array_equal(bf16_round(a), expected)
    m = metrics(np.array([2., 4.]), np.array([1., 2.]))
    assert m['max_abs'] == 2 and m['mean_abs'] == 1.5
    np.testing.assert_allclose([m['rmse'], m['relative_l2'], m['cosine']], [np.sqrt(2.5), 1, 1])
    assert metrics(np.zeros(2), np.zeros(2))['relative_l2'] is None
    # Exact scalar decomposition validates that execution and representation
    # errors describe different comparisons (their norms need not add).
    x = np.array([[.031, -.079]], dtype=np.float32)
    w = np.array([[.091], [.019]], dtype=np.float32)
    ref = x.astype(np.float64) @ w.astype(np.float64)
    represented = x.astype(np.float16).astype(np.float64) @ w.astype(np.float16).astype(np.float64)
    assert metrics(represented, ref)['relative_l2'] > 0
    assert metrics(represented, represented)['max_abs'] == 0
    print('Numerical helpers passed: BF16 ties-to-even, error metrics, zero norms, representation separation.')


if __name__ == '__main__':
    main()
