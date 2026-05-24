import os
import io
import time
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import settings
from src.logger import setup_logging, get_logger
from src.analytics import (
    fit_dose_response,
    fit_regression,
    correct_baseline,
    detect_spectral_peaks,
    run_pca_analysis,
    run_stats_tests,
    detect_outliers
)
from src.reporting import build_pdf_report
from src.workflow import generate_reproduction_script

# 1. Initialize logging
setup_logging()
logger = get_logger("main")

app = FastAPI(
    title="Aetherflow R&D Analytics Suite",
    description="Production-grade Scientific Data Visualization & Analytics Toolkit",
    version="1.0.0"
)

# 2. CORS Policy Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLE_DIR = os.path.join(BASE_DIR, "sample_data")
STATIC_DIR = os.path.join(BASE_DIR, "static")

# Make static directory structure if not exist
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(os.path.join(STATIC_DIR, "css"), exist_ok=True)
os.makedirs(os.path.join(STATIC_DIR, "js"), exist_ok=True)

# ----------------------------------------------------
# Pydantic Schemas for Requests
# ----------------------------------------------------

class DoseResponseRequest(BaseModel):
    data: List[Dict[str, Any]]
    conc_col: str
    resp_cols: List[str]

class SpectroscopyRequest(BaseModel):
    data: List[Dict[str, Any]]
    x_col: str
    y_cols: List[str]
    baseline_method: str = "linear"  # offset, linear, polynomial
    poly_order: int = 2
    prominence: float = 0.02
    min_distance: int = 10

class PCARequest(BaseModel):
    data: List[Dict[str, Any]]
    numeric_cols: List[str]
    group_col: Optional[str] = None

class TrendRequest(BaseModel):
    data: List[Dict[str, Any]]
    x_col: str
    y_col: str
    fit_type: str = "linear"  # linear, exponential, polynomial
    poly_order: int = 2
    outlier_method: str = "iqr"  # iqr, zscore
    outlier_threshold: float = 1.5

class StatsRequest(BaseModel):
    data: List[Dict[str, Any]]
    group_col: str
    value_col: str

class WorkflowExportRequest(BaseModel):
    analysis_type: str
    params: Dict[str, Any]
    filename: str = "experiment_data.csv"

class PDFExportRequest(BaseModel):
    title: str
    metadata: Dict[str, str]
    summary_text: str
    table_headers: List[str]
    table_rows: List[List[Any]]
    charts: List[str]  # Base64 string list

# ----------------------------------------------------
# API Endpoint Implementations
# ----------------------------------------------------

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Parses uploaded CSV/Excel file, returns headers, types, and JSON records.
    Enforces file size limit constraints.
    """
    start_time = time.time()
    filename = file.filename
    
    # Secure validation: Check Content-Length header
    content_length = file.headers.get("content-length")
    if content_length:
        size_bytes = int(content_length)
        if size_bytes > settings.MAX_UPLOAD_SIZE:
            logger.warning(
                "Upload rejected: %s (%s bytes) exceeds maximum size of %s bytes.",
                filename, size_bytes, settings.MAX_UPLOAD_SIZE
            )
            raise HTTPException(
                status_code=413, 
                detail=f"File too large. Maximum allowed size is {settings.MAX_UPLOAD_SIZE / (1024*1024):.1f}MB."
            )

    logger.info("Starting upload parse for file: %s", filename)
    try:
        content = await file.read()
        
        # Double check actual content size
        actual_size = len(content)
        if actual_size > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=413, 
                detail=f"File too large. Maximum allowed size is {settings.MAX_UPLOAD_SIZE / (1024*1024):.1f}MB."
            )

        if filename.endswith('.csv'):
            import pandas as pd
            df = pd.read_csv(io.BytesIO(content))
        elif filename.endswith(('.xls', '.xlsx')):
            import pandas as pd
            df = pd.read_excel(io.BytesIO(content))
        else:
            logger.warning("Upload rejected: Unsupported file format for %s", filename)
            raise HTTPException(
                status_code=400, 
                detail="Unsupported file format. Please upload CSV or Excel."
            )
            
        columns = df.columns.tolist()
        dtypes = {col: str(df[col].dtype) for col in columns}
        numerical_columns = [col for col in columns if pd.api.types.is_numeric_dtype(df[col])]
        
        # Clean infinite and NaN values for JSON output compliance
        records = df.replace({
            pd.NA: None, 
            float('nan'): None, 
            float('inf'): None, 
            float('-inf'): None
        }).to_dict(orient="records")
        
        duration = time.time() - start_time
        logger.info(
            "Parsed upload %s successfully. Row count: %d. Variables: %d. Processing time: %.3fs",
            filename, len(df), len(columns), duration
        )
        
        return {
            "filename": filename,
            "columns": columns,
            "numerical_columns": numerical_columns,
            "dtypes": dtypes,
            "row_count": len(df),
            "data": records
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Internal error reading uploaded file %s", filename)
        raise HTTPException(status_code=500, detail=f"Error reading file: {str(e)}")


@app.get("/api/sample/{dataset_name}")
def get_sample_dataset(dataset_name: str):
    """
    Loads pre-packaged sample files from sample_data/ directory.
    """
    logger.info("Request received for sample dataset: %s", dataset_name)
    filepath = os.path.join(SAMPLE_DIR, f"{dataset_name}.csv")
    if not os.path.exists(filepath):
        logger.warning("Sample dataset not found: %s", dataset_name)
        raise HTTPException(status_code=404, detail=f"Sample dataset '{dataset_name}' not found.")
        
    try:
        import pandas as pd
        df = pd.read_csv(filepath)
        columns = df.columns.tolist()
        numerical_columns = [col for col in columns if pd.api.types.is_numeric_dtype(df[col])]
        records = df.replace({float('nan'): None, float('inf'): None, float('-inf'): None}).to_dict(orient="records")
        
        return {
            "filename": f"{dataset_name}.csv",
            "columns": columns,
            "numerical_columns": numerical_columns,
            "row_count": len(df),
            "data": records
        }
    except Exception as e:
        logger.exception("Error loading sample dataset %s", dataset_name)
        raise HTTPException(status_code=500, detail=f"Error loading sample: {str(e)}")


@app.post("/api/analyze/dose-response")
def analyze_dose_response(req: DoseResponseRequest):
    logger.info(
        "Dose-Response analysis request. Conc Col: %s. Response Channels: %s",
        req.conc_col, req.resp_cols
    )
    start_time = time.time()
    try:
        import pandas as pd
        df = pd.DataFrame(req.data)
        results = {}
        
        for col in req.resp_cols:
            if col not in df.columns:
                logger.warning("Dose-Response target column '%s' missing from payload", col)
                continue
            results[col] = fit_dose_response(df[req.conc_col], df[col])
            
        logger.debug("Dose-response curve fitting complete. Processing duration: %.3fs", time.time() - start_time)
        return results
    except Exception as e:
        logger.exception("Fatal exception during Dose-Response analysis execution")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze/spectroscopy")
def analyze_spectroscopy(req: SpectroscopyRequest):
    logger.info(
        "Spectroscopy fit request. X Col: %s. Channels: %s. Baseline Method: %s",
        req.x_col, req.y_cols, req.baseline_method
    )
    start_time = time.time()
    try:
        import pandas as pd
        df = pd.DataFrame(req.data)
        results = {}
        
        x = df[req.x_col].values
        for col in req.y_cols:
            if col not in df.columns:
                logger.warning("Spectroscopy target column '%s' missing from payload", col)
                continue
            y = df[col].values
            
            # Apply baseline correction
            baseline_res = correct_baseline(x, y, method=req.baseline_method, poly_order=req.poly_order)
            corrected_y = baseline_res["corrected"]
            
            # Run peak detection on corrected signal
            peaks = detect_spectral_peaks(
                x, 
                corrected_y, 
                min_distance=req.min_distance, 
                prominence=req.prominence
            )
            
            results[col] = {
                "baseline": baseline_res["baseline"],
                "corrected": corrected_y,
                "peaks": peaks
            }
            
        logger.debug("Spectroscopic analysis complete. Processing duration: %.3fs", time.time() - start_time)
        return results
    except Exception as e:
        logger.exception("Fatal exception during Spectroscopy analysis execution")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze/pca")
def analyze_pca(req: PCARequest):
    logger.info("PCA dimensional scaling request. Numeric features: %s", req.numeric_cols)
    try:
        import pandas as pd
        df = pd.DataFrame(req.data)
        res = run_pca_analysis(df, req.numeric_cols, req.group_col)
        if not res.get("success", False):
            raise HTTPException(status_code=400, detail=res.get("error", "PCA analysis failed."))
        return res
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Fatal exception during PCA computation")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze/trend")
def analyze_trend(req: TrendRequest):
    logger.info(
        "Trend fitting request. Y: %s vs X: %s. Model Type: %s. Outliers Method: %s",
        req.y_col, req.x_col, req.fit_type, req.outlier_method
    )
    try:
        import pandas as pd
        df = pd.DataFrame(req.data)
        
        # 1. Outlier detection
        outliers_res = detect_outliers(
            df, 
            req.y_col, 
            method=req.outlier_method, 
            threshold=req.outlier_threshold
        )
        outlier_indices = outliers_res.get("indices", []) if isinstance(outliers_res, dict) else []
        
        # 2. Fit regression on CLEAN data
        df_clean = df.drop(index=outlier_indices) if outlier_indices else df
        
        fit_res = fit_regression(
            df_clean[req.x_col], 
            df_clean[req.y_col], 
            model_type=req.fit_type, 
            poly_degree=req.poly_order
        )
        
        return {
            "outliers": outliers_res,
            "fit": fit_res
        }
    except Exception as e:
        logger.exception("Fatal exception during Trend model fitting execution")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze/stats")
def analyze_stats(req: StatsRequest):
    logger.info("Statistical inference test request. Variable: %s by Group: %s", req.value_col, req.group_col)
    try:
        import pandas as pd
        df = pd.DataFrame(req.data)
        res = run_stats_tests(df, req.group_col, req.value_col)
        if not res.get("success", False):
            raise HTTPException(status_code=400, detail=res.get("error", "Statistical analysis failed."))
        return res
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Fatal exception during statistical inference execution")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/export/workflow")
def export_workflow(req: WorkflowExportRequest):
    logger.info("Workflow export request for type: %s", req.analysis_type)
    try:
        script_content = generate_reproduction_script(
            req.analysis_type, 
            req.params, 
            req.filename
        )
        return {
            "script": script_content,
            "filename": f"reproduce_{req.analysis_type.replace('-', '_')}.py"
        }
    except Exception as e:
        logger.exception("Error generating reproduction script")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/export/pdf")
def export_pdf(req: PDFExportRequest):
    logger.info("PDF report generation request. Document Title: %s", req.title)
    start_time = time.time()
    try:
        pdf_bytes = build_pdf_report(
            title=req.title,
            metadata=req.metadata,
            summary_text=req.summary_text,
            table_headers=req.table_headers,
            table_rows=req.table_rows,
            chart_base64_list=req.charts
        )
        
        duration = time.time() - start_time
        logger.info("Compiled PDF document successfully in %.3fs. Size: %d bytes", duration, len(pdf_bytes))
        
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=rd_analytics_report.pdf"}
        )
    except Exception as e:
        logger.exception("Error building PDF report")
        raise HTTPException(status_code=500, detail=str(e))

# ----------------------------------------------------
# Static Server Fallback Routing
# ----------------------------------------------------

# Mount static folder
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
def read_root():
    """
    Direct root access to static index.html.
    """
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse("<h2>Aetherflow Analytics UI has not been built yet. Please create index.html in /static folder.</h2>")
