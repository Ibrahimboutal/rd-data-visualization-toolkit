import pytest
import io
import base64
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_read_root():
    """
    Assert root landing page is accessible.
    """
    res = client.get("/")
    assert res.status_code == 200

def test_get_sample_dataset():
    """
    Assert pre-packaged sample dataset routes load data.
    """
    res = client.get("/api/sample/dose_response")
    assert res.status_code == 200
    json_data = res.json()
    assert json_data["filename"] == "dose_response.csv"
    assert "Concentration_M" in json_data["columns"]
    assert "Compound_A" in json_data["numerical_columns"]
    assert json_data["row_count"] > 0
    assert len(json_data["data"]) == json_data["row_count"]

def test_get_sample_dataset_not_found():
    """
    Assert invalid sample datasets return HTTP 404.
    """
    res = client.get("/api/sample/invalid_dataset_name")
    assert res.status_code == 404
    assert "not found" in res.json()["detail"]

def test_upload_csv_file():
    """
    Test uploading a mock CSV file to the API upload handler.
    """
    csv_content = (
        "Wavelength,Sample_A,Sample_B\n"
        "400,0.12,0.15\n"
        "402,0.13,0.16\n"
        "404,0.14,0.18\n"
        "406,0.15,0.22\n"
        "408,0.16,0.25\n"
    )
    file_bytes = csv_content.encode("utf-8")
    
    # Post file
    res = client.post(
        "/api/upload",
        files={"file": ("test.csv", file_bytes, "text/csv")}
    )
    
    assert res.status_code == 200
    json_data = res.json()
    assert json_data["filename"] == "test.csv"
    assert json_data["row_count"] == 5
    assert json_data["columns"] == ["Wavelength", "Sample_A", "Sample_B"]
    assert json_data["numerical_columns"] == ["Wavelength", "Sample_A", "Sample_B"]

def test_analyze_dose_response_route():
    """
    Assert dose response analytical route works.
    """
    # Simple sigmoid data
    data = [
        {"conc": 1e-9, "resp": 5.0},
        {"conc": 1e-8, "resp": 8.0},
        {"conc": 1e-7, "resp": 40.0},
        {"conc": 1e-6, "resp": 85.0},
        {"conc": 1e-5, "resp": 95.0},
        {"conc": 1e-4, "resp": 98.0},
    ]
    
    payload = {
        "data": data,
        "conc_col": "conc",
        "resp_cols": ["resp"]
    }
    
    res = client.post("/api/analyze/dose-response", json=payload)
    assert res.status_code == 200
    json_data = res.json()
    assert "resp" in json_data
    assert json_data["resp"]["success"] is True
    assert json_data["resp"]["r_squared"] > 0.90
    assert "ec50" in json_data["resp"]

def test_analyze_spectroscopy_route():
    """
    Assert spectroscopy baseline and peak finder endpoint works.
    """
    data = [
        {"wl": 400, "intensity": 0.1},
        {"wl": 405, "intensity": 0.15},
        {"wl": 410, "intensity": 0.8}, # peak
        {"wl": 415, "intensity": 0.2},
        {"wl": 420, "intensity": 0.12},
    ]
    
    payload = {
        "data": data,
        "x_col": "wl",
        "y_cols": ["intensity"],
        "baseline_method": "linear",
        "poly_order": 2,
        "prominence": 0.05,
        "min_distance": 2
    }
    
    res = client.post("/api/analyze/spectroscopy", json=payload)
    assert res.status_code == 200
    json_data = res.json()
    assert "intensity" in json_data
    assert len(json_data["intensity"]["baseline"]) == 5
    assert len(json_data["intensity"]["corrected"]) == 5
    assert len(json_data["intensity"]["peaks"]) == 1
    assert json_data["intensity"]["peaks"][0]["wavelength"] == 410

def test_analyze_pca_route():
    """
    Assert PCA calculation endpoint works.
    """
    data = [
        {"feat1": 2.5, "feat2": 5.0, "feat3": 1.2, "group": "Ctrl"},
        {"feat1": 2.7, "feat2": 5.4, "feat3": 1.1, "group": "Ctrl"},
        {"feat1": 8.1, "feat2": 16.2, "feat3": 3.4, "group": "Treated"},
        {"feat1": 8.3, "feat2": 16.5, "feat3": 3.3, "group": "Treated"},
        {"feat1": 7.9, "feat2": 15.8, "feat3": 3.5, "group": "Treated"},
    ]
    
    payload = {
        "data": data,
        "numeric_cols": ["feat1", "feat2", "feat3"],
        "group_col": "group"
    }
    
    res = client.post("/api/analyze/pca", json=payload)
    assert res.status_code == 200
    json_data = res.json()
    assert json_data["success"] is True
    assert len(json_data["scores"]) == 5
    assert len(json_data["loadings"]) == 3
    assert len(json_data["variance_explained"]) > 0

def test_analyze_trend_route():
    """
    Assert trend fitting and outlier detection works.
    """
    data = [
        {"x": 1.0, "y": 2.0},
        {"x": 2.0, "y": 4.1},
        {"x": 3.0, "y": 6.0},
        {"x": 4.0, "y": 25.0}, # Outlier
        {"x": 5.0, "y": 10.2},
        {"x": 6.0, "y": 12.1},
    ]
    
    payload = {
        "data": data,
        "x_col": "x",
        "y_col": "y",
        "fit_type": "linear",
        "outlier_method": "iqr",
        "outlier_threshold": 1.5
    }
    
    res = client.post("/api/analyze/trend", json=payload)
    assert res.status_code == 200
    json_data = res.json()
    assert 3 in json_data["outliers"]["indices"] # index 3 (y=25.0) is flagged
    assert json_data["fit"]["success"] is True
    assert pytest.approx(json_data["fit"]["slope"], abs=0.2) == 2.0

def test_analyze_stats_route():
    """
    Assert t-test and summaries work.
    """
    data = [
        {"group": "Ctrl", "value": 5.1},
        {"group": "Ctrl", "value": 4.9},
        {"group": "Ctrl", "value": 5.0},
        {"group": "Treated", "value": 12.2},
        {"group": "Treated", "value": 11.8},
        {"group": "Treated", "value": 12.0},
    ]
    
    payload = {
        "data": data,
        "group_col": "group",
        "value_col": "value"
    }
    
    res = client.post("/api/analyze/stats", json=payload)
    assert res.status_code == 200
    json_data = res.json()
    assert json_data["success"] is True
    assert json_data["test_type"] == "Independent t-test"
    assert json_data["significant"] is True
    assert len(json_data["summaries"]) == 2

def test_export_workflow_route():
    """
    Assert python script replication generation works.
    """
    payload = {
        "analysis_type": "dose-response",
        "params": {
            "conc_col": "Concentration_M",
            "resp_cols": ["Compound_A"]
        },
        "filename": "cell_assay.csv"
    }
    res = client.post("/api/export/workflow", json=payload)
    assert res.status_code == 200
    json_data = res.json()
    assert "script" in json_data
    assert "reproduce_" in json_data["filename"]
    assert "scipy.optimize" in json_data["script"]

def test_export_pdf_route():
    """
    Assert ReportLab PDF generation route returns a PDF stream.
    """
    # Create a tiny mock base64 image (1x1 transparent pixel)
    img_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
    
    payload = {
        "title": "Unit Test Analytics PDF",
        "metadata": {
            "Lead Analyst": "Dr. Test",
            "Project": "PRJ-999"
        },
        "summary_text": "This is a unit test executive summary text.",
        "table_headers": ["Column A", "Column B"],
        "table_rows": [["1.0", "Pass"], ["2.0", "Pass"]],
        "charts": [img_b64]
    }
    
    res = client.post("/api/export/pdf", json=payload)
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert len(res.content) > 1000 # should be a valid size PDF
