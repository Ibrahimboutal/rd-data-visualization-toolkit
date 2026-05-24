import pytest
import numpy as np
import pandas as pd
from src.analytics import (
    fit_dose_response,
    fit_regression,
    correct_baseline,
    detect_spectral_peaks,
    run_pca_analysis,
    run_stats_tests,
    detect_outliers
)

def test_dose_response_fitting():
    """
    Generate synthetic Hill equation data and ensure curve fit recovers correct parameters.
    """
    concs = np.array([1e-9, 3e-9, 1e-8, 3e-8, 1e-7, 3e-7, 1e-6, 3e-6, 1e-5, 3e-5, 1e-4, 1e-3])
    x = np.log10(concs)
    
    # Target params: bottom=5, top=95, logEC50=-6.0 (EC50 = 1e-6), hill_slope=-1.2
    # y = bottom + (top - bottom) / (1 + 10^((logEC50 - x) * hill_slope))
    def true_hill(log_c):
        return 5.0 + (95.0 - 5.0) / (1.0 + 10**((-6.0 - log_c) * -1.2))
        
    responses = true_hill(x)
    
    # Run fit
    res = fit_dose_response(concs, responses)
    
    assert res["success"] is True
    assert pytest.approx(res["bottom"], abs=0.5) == 5.0
    assert pytest.approx(res["top"], abs=0.5) == 95.0
    assert pytest.approx(res["log_ec50"], abs=0.1) == -6.0
    assert pytest.approx(res["ec50"], rel=0.3) == 1e-6
    assert pytest.approx(res["hill_slope"], abs=0.1) == -1.2
    assert res["r_squared"] > 0.99

def test_regression_fitting():
    """
    Test linear, exponential, and polynomial regression models.
    """
    x = np.linspace(1, 10, 10)
    
    # 1. Linear Fit: y = 2.5x + 4.2
    y_lin = 2.5 * x + 4.2
    res_lin = fit_regression(x, y_lin, model_type="linear")
    assert res_lin["success"] is True
    assert pytest.approx(res_lin["slope"]) == 2.5
    assert pytest.approx(res_lin["intercept"]) == 4.2
    assert res_lin["r_squared"] > 0.999
    
    # 2. Exponential Fit: y = 2.0 * e^(0.5x)
    y_exp = 2.0 * np.exp(0.5 * x)
    res_exp = fit_regression(x, y_exp, model_type="exponential")
    assert res_exp["success"] is True
    assert pytest.approx(res_exp["a"], rel=0.01) == 2.0
    assert pytest.approx(res_exp["b"], rel=0.01) == 0.5
    
    # 3. Polynomial Fit (deg 2): y = 1.5x^2 - 3.0x + 5.0
    y_poly = 1.5 * x**2 - 3.0 * x + 5.0
    res_poly = fit_regression(x, y_poly, model_type="polynomial", poly_degree=2)
    assert res_poly["success"] is True
    assert pytest.approx(res_poly["coefficients"][0], abs=0.01) == 1.5
    assert pytest.approx(res_poly["coefficients"][1], abs=0.01) == -3.0
    assert pytest.approx(res_poly["coefficients"][2], abs=0.01) == 5.0

def test_baseline_correction():
    """
    Test subtraction of a linear baseline drift.
    """
    x = np.linspace(10, 100, 91)
    # Signal is a peak at x=50, sitting on top of slanted baseline y = 0.5x + 2
    baseline = 0.5 * x + 2
    peak = 5.0 * np.exp(-((x - 50)**2) / (2 * 5**2))
    y = baseline + peak
    
    res = correct_baseline(x, y, method="linear")
    
    # The corrected signal should be close to the pure peak
    corrected_y = np.array(res["corrected"])
    assert pytest.approx(corrected_y[0], abs=0.1) == 0.0 # pure baseline at boundaries
    assert pytest.approx(corrected_y[-1], abs=0.1) == 0.0
    assert pytest.approx(np.max(corrected_y), abs=0.1) == 5.0 # peak height preserved

def test_peak_detection():
    """
    Test finding peaks in spectral data.
    """
    x = np.arange(400, 800, 1)
    # Generate two peaks: at 500nm (height 1.0) and 650nm (height 0.8)
    y = 1.0 * np.exp(-((x - 500)**2) / (2 * 10**2)) + \
        0.8 * np.exp(-((x - 650)**2) / (2 * 8**2))
        
    peaks = detect_spectral_peaks(x, y, prominence=0.05)
    
    assert len(peaks) == 2
    wavelengths = [p["wavelength"] for p in peaks]
    assert 500 in wavelengths
    assert 650 in wavelengths

def test_outlier_detection():
    """
    Verify outlier indexes are correctly identified.
    """
    data = [10.2, 10.5, 9.8, 10.1, 10.4, 25.0, 9.9, 10.3, 1.0, 10.2] # 25.0 is high outlier, 1.0 is low outlier
    df = pd.DataFrame({"value": data})
    
    # 1. IQR Method
    res_iqr = detect_outliers(df, "value", method="iqr", threshold=1.5)
    assert 5 in res_iqr["indices"] # 25.0 is at index 5
    assert 8 in res_iqr["indices"] # 1.0 is at index 8
    assert len(res_iqr["indices"]) == 2

    # 2. Z-Score Method (threshold=1.5 ensures both extreme values are caught in small sample)
    res_z = detect_outliers(df, "value", method="zscore", threshold=1.5)
    assert 5 in res_z["indices"] # 25.0 is > 1.5 std devs from mean
    assert 8 in res_z["indices"] # 1.0 is > 1.5 std devs from mean


def test_pca_analysis():
    """
    Check Principal Component dimension reduction returns correct scores & loadings.
    """
    # Create two correlated variables
    np.random.seed(0)
    f1 = np.random.normal(10, 2, 50)
    f2 = 2.0 * f1 + np.random.normal(0, 0.5, 50) # strongly correlated
    
    df = pd.DataFrame({
        "feat1": f1,
        "feat2": f2,
        "group": ["A"] * 25 + ["B"] * 25
    })
    
    res = run_pca_analysis(df, ["feat1", "feat2"], "group")
    
    assert res["success"] is True
    assert res["n_components"] == 2
    assert len(res["scores"]) == 50
    assert len(res["loadings"]) == 2
    assert res["variance_explained"][0] > 0.90 # PC1 should capture >90% variance due to correlation

def test_stats_tests():
    """
    Validate statistical comparisons (ANOVA and t-test).
    """
    np.random.seed(0)
    # Group A: mean 5.0, Group B: mean 8.0 (statistically distinct)
    vals_a = np.random.normal(5.0, 0.5, 20)
    vals_b = np.random.normal(8.0, 0.5, 20)
    
    df = pd.DataFrame({
        "group": ["A"] * 20 + ["B"] * 20,
        "value": np.concatenate([vals_a, vals_b])
    })
    
    res = run_stats_tests(df, "group", "value")
    
    assert res["success"] is True
    assert res["test_type"] == "Independent t-test"
    assert res["significant"] is True
    assert res["p_value"] < 0.001
    assert len(res["summaries"]) == 2
    assert res["pairwise"][0]["significance"] == "***"
