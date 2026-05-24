import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from scipy.signal import find_peaks
import scipy.stats as stats
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

def hill_equation(x, bottom, top, log_ec50, hill_slope):
    """
    4-parameter logistic curve (Hill equation).
    x is log10(Concentration)
    """
    return bottom + (top - bottom) / (1.0 + 10**((log_ec50 - x) * hill_slope))

def fit_dose_response(concentrations, responses):
    """
    Fits the Hill equation to concentration-response data.
    concentrations: array-like of raw concentration values (e.g., in Molar)
    responses: array-like of response values (e.g., % viability)
    Returns a dict of fitted parameters and statistics.
    """
    try:
        # Avoid log of zero by replacing with a tiny value or filtering
        concs = np.array(concentrations, dtype=float)
        resps = np.array(responses, dtype=float)
        
        # Filter out invalid values
        valid = (concs > 0) & (~np.isnan(concs)) & (~np.isnan(resps))
        concs = concs[valid]
        resps = resps[valid]
        
        if len(concs) < 4:
            return {"error": "At least 4 data points are required to fit a 4-parameter logistic curve."}
            
        x = np.log10(concs)
        
        # Initial guesses
        bottom_guess = min(resps)
        top_guess = max(resps)
        log_ec50_guess = np.mean(x)
        
        # Estimate slope direction
        if resps[np.argmin(x)] > resps[np.argmax(x)]:
            slope_guess = -1.0  # Inhibitory curve
        else:
            slope_guess = 1.0   # Stimulatory curve
            
        p0 = [bottom_guess, top_guess, log_ec50_guess, slope_guess]
        
        # Parameter bounds: bottom, top, log_ec50, hill_slope
        bounds = (
            [-100, 0, min(x) - 3, -5.0],
            [100, 250, max(x) + 3, 5.0]
        )
        
        popt, pcov = curve_fit(hill_equation, x, resps, p0=p0, bounds=bounds, maxfev=10000)
        
        bottom, top, log_ec50, hill_slope = popt
        ec50 = 10**log_ec50
        
        # Calculate standard errors from covariance matrix diagonal
        perr = np.sqrt(np.diag(pcov))
        
        # Calculate R-squared
        fitted_y = hill_equation(x, *popt)
        ss_res = np.sum((resps - fitted_y) ** 2)
        ss_tot = np.sum((resps - np.mean(resps)) ** 2)
        r_squared = 1.0 - (ss_res / ss_tot) if ss_tot != 0 else 0.0
        
        # Generate smooth curve for plotting
        x_smooth = np.linspace(min(x) - 0.5, max(x) + 0.5, 200)
        y_smooth = hill_equation(x_smooth, *popt)
        concs_smooth = 10**x_smooth
        
        return {
            "success": True,
            "bottom": float(bottom),
            "top": float(top),
            "log_ec50": float(log_ec50),
            "ec50": float(ec50),
            "hill_slope": float(hill_slope),
            "r_squared": float(r_squared),
            "bottom_err": float(perr[0]),
            "top_err": float(perr[1]),
            "log_ec50_err": float(perr[2]),
            "hill_slope_err": float(perr[3]),
            "concs_smooth": concs_smooth.tolist(),
            "resps_smooth": y_smooth.tolist()
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

def fit_regression(x, y, model_type="linear", poly_degree=2):
    """
    Fits standard regression models.
    model_type: 'linear', 'exponential', 'polynomial'
    """
    x = np.array(x, dtype=float)
    y = np.array(y, dtype=float)
    
    # Filter out NaNs
    valid = (~np.isnan(x)) & (~np.isnan(y))
    x = x[valid]
    y = y[valid]
    
    if len(x) < 2:
        return {"error": "At least 2 data points required for regression."}
        
    try:
        x_sort_idx = np.argsort(x)
        x_sorted = x[x_sort_idx]
        
        x_smooth = np.linspace(min(x), max(x), 200)
        
        if model_type == "linear":
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
            r_squared = r_value ** 2
            
            y_smooth = slope * x_smooth + intercept
            equation = f"y = {slope:.4f}x + {intercept:.4f}"
            
            return {
                "success": True,
                "model_type": "linear",
                "slope": float(slope),
                "intercept": float(intercept),
                "r_squared": float(r_squared),
                "p_value": float(p_value),
                "equation": equation,
                "x_smooth": x_smooth.tolist(),
                "y_smooth": y_smooth.tolist()
            }
            
        elif model_type == "exponential":
            # y = a * e^(b * x) => ln(y) = ln(a) + b * x
            # y values must be positive
            pos_mask = y > 0
            if np.sum(pos_mask) < 2:
                return {"error": "Exponential fit requires positive y values."}
                
            x_pos = x[pos_mask]
            y_pos = y[pos_mask]
            
            ln_y = np.log(y_pos)
            slope, intercept, r_value, p_value, std_err = stats.linregress(x_pos, ln_y)
            
            a = np.exp(intercept)
            b = slope
            
            # R2 on the actual space
            fitted_y = a * np.exp(b * x_pos)
            ss_res = np.sum((y_pos - fitted_y) ** 2)
            ss_tot = np.sum((y_pos - np.mean(y_pos)) ** 2)
            r_squared = 1.0 - (ss_res / ss_tot) if ss_tot != 0 else 0.0
            
            y_smooth = a * np.exp(b * x_smooth)
            equation = f"y = {a:.4f} * e^({b:.4f}x)"
            
            return {
                "success": True,
                "model_type": "exponential",
                "a": float(a),
                "b": float(b),
                "r_squared": float(r_squared),
                "equation": equation,
                "x_smooth": x_smooth.tolist(),
                "y_smooth": y_smooth.tolist()
            }
            
        elif model_type == "polynomial":
            if len(x) <= poly_degree:
                return {"error": f"Degree {poly_degree} polynomial requires at least {poly_degree + 1} data points."}
                
            coeffs = np.polyfit(x, y, poly_degree)
            p = np.poly1d(coeffs)
            
            # R-squared
            fitted_y = p(x)
            ss_res = np.sum((y - fitted_y) ** 2)
            ss_tot = np.sum((y - np.mean(y)) ** 2)
            r_squared = 1.0 - (ss_res / ss_tot) if ss_tot != 0 else 0.0
            
            y_smooth = p(x_smooth)
            
            # Equation string
            terms = []
            for i, c in enumerate(coeffs):
                deg = poly_degree - i
                if deg > 1:
                    terms.append(f"{c:.4f}x^{deg}")
                elif deg == 1:
                    terms.append(f"{c:.4f}x")
                else:
                    terms.append(f"{c:.4f}")
            equation = "y = " + " + ".join(terms).replace("+ -", "- ")
            
            return {
                "success": True,
                "model_type": f"polynomial (deg {poly_degree})",
                "coefficients": [float(c) for c in coeffs],
                "r_squared": float(r_squared),
                "equation": equation,
                "x_smooth": x_smooth.tolist(),
                "y_smooth": y_smooth.tolist()
            }
        else:
            return {"error": f"Unknown model type: {model_type}"}
            
    except Exception as e:
        return {"success": False, "error": str(e)}

def correct_baseline(wavelengths, intensities, method="linear", poly_order=2):
    """
    Applies baseline subtraction to spectroscopy/chromatography data.
    """
    x = np.array(wavelengths, dtype=float)
    y = np.array(intensities, dtype=float)
    
    if method == "offset":
        baseline = np.full_like(y, np.min(y))
    elif method == "linear":
        # Straight line between first and last data point
        x0, x1 = x[0], x[-1]
        y0, y1 = y[0], y[-1]
        slope = (y1 - y0) / (x1 - x0)
        baseline = y0 + slope * (x - x0)
    elif method == "polynomial":
        # Fit a polynomial to the signal and treat it as baseline
        # In scientific spectroscopy, baseline is fitted to local minima
        # For simplicity in this toolkit, we fit a low degree polynomial to the whole signal
        coeffs = np.polyfit(x, y, poly_order)
        baseline = np.polyval(coeffs, x)
    else:
        baseline = np.zeros_like(y)
        
    corrected_y = y - baseline
    
    return {
        "baseline": baseline.tolist(),
        "corrected": corrected_y.tolist()
    }

def detect_spectral_peaks(wavelengths, intensities, threshold=None, min_distance=10, prominence=0.02):
    """
    Identifies peaks in spectroscopy/chromatography profiles.
    """
    x = np.array(wavelengths, dtype=float)
    y = np.array(intensities, dtype=float)
    
    # Normalize prominence based on signal height if not custom
    y_range = np.max(y) - np.min(y)
    actual_prominence = prominence * y_range if prominence < 1.0 else prominence
    
    indices, properties = find_peaks(y, height=threshold, distance=min_distance, prominence=actual_prominence)
    
    peaks = []
    for idx in indices:
        peaks.append({
            "index": int(idx),
            "wavelength": float(x[idx]),
            "intensity": float(y[idx]),
            "prominence": float(properties.get("prominences", [0.0])[indices.tolist().index(idx)] if "prominences" in properties else 0.0),
            "height": float(properties.get("peak_heights", [0.0])[indices.tolist().index(idx)] if "peak_heights" in properties else y[idx])
        })
        
    return peaks

def run_pca_analysis(df, numeric_cols, group_col=None):
    """
    Calculates Principal Components for high-dimensional dataset.
    """
    if len(numeric_cols) < 2:
        return {"error": "PCA analysis requires at least 2 numerical features."}
        
    # Drop rows with NaNs in select columns
    active_df = df[numeric_cols + ([group_col] if group_col else [])].dropna()
    
    if len(active_df) < 5:
        return {"error": "At least 5 non-null rows required to perform PCA."}
        
    try:
        # Standardize features
        scaler = StandardScaler()
        x_scaled = scaler.fit_transform(active_df[numeric_cols])
        
        # Fit PCA
        n_components = min(3, len(numeric_cols))
        pca = PCA(n_components=n_components)
        pca_scores = pca.fit_transform(x_scaled)
        
        # Loadings
        loadings = pca.components_.T # Shape: (n_features, n_components)
        
        # Structure results
        scores_data = []
        for i in range(len(active_df)):
            row_dict = {
                "row_index": int(active_df.index[i]),
                "PC1": float(pca_scores[i, 0]),
                "PC2": float(pca_scores[i, 1]) if n_components > 1 else 0.0,
                "PC3": float(pca_scores[i, 2]) if n_components > 2 else 0.0,
            }
            if group_col:
                row_dict["group"] = str(active_df.iloc[i][group_col])
            scores_data.append(row_dict)
            
        loadings_data = []
        for i, col in enumerate(numeric_cols):
            loadings_data.append({
                "feature": col,
                "PC1": float(loadings[i, 0]),
                "PC2": float(loadings[i, 1]) if n_components > 1 else 0.0,
                "PC3": float(loadings[i, 2]) if n_components > 2 else 0.0
            })
            
        variance_ratio = [float(v) for v in pca.explained_variance_ratio_]
        cumulative_variance = [float(v) for v in np.cumsum(pca.explained_variance_ratio_)]
        
        return {
            "success": True,
            "variance_explained": variance_ratio,
            "cumulative_variance": cumulative_variance,
            "scores": scores_data,
            "loadings": loadings_data,
            "n_components": n_components
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

def run_stats_tests(df, group_col, value_col):
    """
    Performs One-way ANOVA or t-tests on grouped data.
    """
    # Clean data
    clean_df = df[[group_col, value_col]].dropna()
    clean_df[value_col] = pd.to_numeric(clean_df[value_col], errors='coerce')
    clean_df = clean_df.dropna()
    
    groups = clean_df[group_col].unique()
    
    if len(groups) < 2:
        return {"error": "Statistical testing requires at least 2 distinct groups."}
        
    group_data = [clean_df[clean_df[group_col] == g][value_col].values for g in groups]
    
    # Calculate group summaries
    summaries = []
    for g, data in zip(groups, group_data):
        if len(data) == 0:
            continue
        summaries.append({
            "group": str(g),
            "count": int(len(data)),
            "mean": float(np.mean(data)),
            "std": float(np.std(data)) if len(data) > 1 else 0.0,
            "se": float(stats.sem(data)) if len(data) > 1 else 0.0,
            "ci_lower": float(np.mean(data) - 1.96 * stats.sem(data)) if len(data) > 1 else float(np.mean(data)),
            "ci_upper": float(np.mean(data) + 1.96 * stats.sem(data)) if len(data) > 1 else float(np.mean(data))
        })
        
    results = {
        "summaries": summaries,
        "test_type": "",
        "statistic": 0.0,
        "p_value": 1.0,
        "significant": False,
        "pairwise": []
    }
    
    try:
        # Determine test type
        if len(groups) == 2:
            results["test_type"] = "Independent t-test"
            stat, pval = stats.ttest_ind(group_data[0], group_data[1], equal_var=False)
            results["statistic"] = float(stat) if not np.isnan(stat) else 0.0
            results["p_value"] = float(pval) if not np.isnan(pval) else 1.0
            results["significant"] = results["p_value"] < 0.05
        else:
            results["test_type"] = "One-way ANOVA"
            # Filter groups with fewer than 2 elements for ANOVA safely
            valid_groups = [g for g in group_data if len(g) >= 2]
            if len(valid_groups) >= 2:
                stat, pval = stats.f_oneway(*valid_groups)
                results["statistic"] = float(stat) if not np.isnan(stat) else 0.0
                results["p_value"] = float(pval) if not np.isnan(pval) else 1.0
                results["significant"] = results["p_value"] < 0.05
            else:
                results["error"] = "Insufficient data in groups for ANOVA (need at least 2 samples per group)."
                
        # Run pairwise t-tests for detailed reporting (Post-hoc simple comparison)
        pairwise = []
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                g1_data = group_data[i]
                g2_data = group_data[j]
                if len(g1_data) >= 2 and len(g2_data) >= 2:
                    t_stat, p_val = stats.ttest_ind(g1_data, g2_data, equal_var=False)
                    
                    # Sig marker
                    if p_val < 0.001:
                        stars = "***"
                    elif p_val < 0.01:
                        stars = "**"
                    elif p_val < 0.05:
                        stars = "*"
                    else:
                        stars = "ns"
                        
                    pairwise.append({
                        "group1": str(groups[i]),
                        "group2": str(groups[j]),
                        "t_statistic": float(t_stat) if not np.isnan(t_stat) else 0.0,
                        "p_value": float(p_val) if not np.isnan(p_val) else 1.0,
                        "significance": stars
                    })
        results["pairwise"] = pairwise
        results["success"] = True
    except Exception as e:
        results["success"] = False
        results["error"] = str(e)
        
    return results

def detect_outliers(df, col, method="iqr", threshold=1.5):
    """
    Identifies index positions of outliers in a series.
    method: 'iqr' or 'zscore'
    """
    series = pd.to_numeric(df[col], errors='coerce')
    clean_series = series.dropna()
    
    if len(clean_series) < 3:
        return []
        
    try:
        if method == "iqr":
            q1 = clean_series.quantile(0.25)
            q3 = clean_series.quantile(0.75)
            iqr = q3 - q1
            lower_bound = q1 - threshold * iqr
            upper_bound = q3 + threshold * iqr
            
            outlier_mask = (clean_series < lower_bound) | (clean_series > upper_bound)
            outlier_indices = clean_series[outlier_mask].index.tolist()
            
            return {
                "indices": outlier_indices,
                "lower_bound": float(lower_bound),
                "upper_bound": float(upper_bound),
                "q1": float(q1),
                "q3": float(q3)
            }
        elif method == "zscore":
            mean = clean_series.mean()
            std = clean_series.std()
            if std == 0:
                return {"indices": [], "mean": float(mean), "std": 0.0}
                
            z_scores = (clean_series - mean) / std
            outlier_mask = np.abs(z_scores) > threshold
            outlier_indices = clean_series[outlier_mask].index.tolist()
            
            return {
                "indices": outlier_indices,
                "mean": float(mean),
                "std": float(std)
            }
    except Exception as e:
        print(f"Error detecting outliers: {e}")
        return {"indices": [], "error": str(e)}
