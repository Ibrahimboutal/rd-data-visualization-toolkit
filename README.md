# Aetherflow R&D Analytics Suite

> **A production-grade scientific data visualization and analytics toolkit** for research laboratories and analytical workgroups — featuring interactive Plotly.js charts, statistical inference, curve fitting, spectral analysis, and reproducible Python workflow exports.

---

## ✨ Feature Overview

| Capability | Details |
|---|---|
| **Dose-Response Fitting** | 4-parameter Hill/logistic equation → EC₅₀, IC₅₀, Hill slope, R², std errors |
| **Spectroscopic Analysis** | Linear/polynomial baseline subtraction + prominence-based peak detection |
| **Trend Analysis** | Linear, exponential, polynomial regression with IQR/Z-score outlier flagging |
| **Statistical Inference** | One-way ANOVA / independent t-test, pairwise comparisons, significance markers |
| **PCA Dimensionality Reduction** | StandardScaler + sklearn PCA; score plots + biplot loadings |
| **PDF Report Compiler** | ReportLab-generated reports with metadata, chart images, and stats tables |
| **Workflow Script Export** | Self-contained Python scripts reproducing any analysis offline |
| **Glassmorphic Dark-Mode UI** | Outfit font, blur panels, neon gradients, fully responsive |

---

## 🏗️ Architecture

```
Browser (Plotly.js SPA)
        ↕  REST / JSON
FastAPI (Python 3.12) ── config.py (Pydantic Settings)
    ├── src/analytics.py    ← scipy · sklearn · numpy
    ├── src/reporting.py    ← ReportLab PDF engine
    ├── src/workflow.py     ← Python script code generator
    └── src/logger.py       ← Structured console logger
```

---

## 📁 Project Structure

```text
rd-data-visualization-toolkit/
├── main.py                 # FastAPI app — endpoints, CORS, logging, size guards
├── config.py               # Pydantic Settings — loaded from .env
├── requirements.txt        # Pinned Python dependencies
├── pyproject.toml          # Ruff linting + Black formatting + pytest config
├── Dockerfile              # Multi-stage, non-root secure container
├── docker-compose.yml      # One-command deployment with health checks
├── generate_data.py        # Reproducible sample dataset generator (stdlib only)
├── .env.example            # Reference environment template (commit this)
├── .gitignore
├── README.md
│
├── src/
│   ├── analytics.py        # Curve fitting, PCA, ANOVA/t-test, outlier detection
│   ├── reporting.py        # PDF generation (ReportLab)
│   ├── workflow.py         # Offline reproduction script generator
│   └── logger.py           # Configurable structured logger
│
├── static/
│   ├── index.html          # Single-page dashboard
│   ├── css/style.css       # Dark mode, glassmorphism, micro-animations
│   └── js/app.js           # Plotly rendering, REST calls, PDF export
│
├── sample_data/
│   ├── dose_response.csv       # Sigmoidal assays — 3 compounds
│   ├── spectroscopy.csv        # UV-Vis spectra with baseline drift
│   ├── high_dim_cells.csv      # Cellular morphology — 3 treatment groups
│   └── batch_trends.csv        # Bioreactor time-series with injected anomalies
│
└── tests/
    ├── test_analytics.py   # 7 unit tests (fits, PCA, ANOVA, outliers)
    └── test_api.py         # 11 integration tests (all REST endpoints)
```

---

## ⚡ Quickstart

### Prerequisites
- Python 3.12+
- pip

### 1 — Clone & create environment

```bash
git clone <repo-url>
cd rd-data-visualization-toolkit

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 2 — Install dependencies

```bash
pip install -r requirements.txt
```

### 3 — Configure environment

```bash
cp .env.example .env
# Edit .env with your preferred settings
```

### 4 — Generate sample datasets

```bash
python generate_data.py
```

### 5 — Run the server

```bash
# Development (with auto-reload)
python -m uvicorn main:app --port 8000 --reload

# Production
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000** in your browser.

---

## 🐳 Docker Deployment

```bash
# Build and start in detached mode
docker compose up -d --build

# View logs
docker compose logs -f

# Stop
docker compose down
```

Service will be available at **http://localhost:8000** with a health check running every 30 seconds.

---

## ⚙️ Environment Configuration

Copy `.env.example` to `.env` and adjust as needed:

| Variable | Default | Description |
|---|---|---|
| `ENV` | `production` | Runtime mode (`development` / `staging` / `production`) |
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `8000` | Server listen port |
| `MAX_UPLOAD_SIZE` | `52428800` | Max file upload size in bytes (default 50 MB) |
| `ALLOWED_ORIGINS` | `["*"]` | CORS allowed origins (lock down in production) |
| `LOG_LEVEL` | `INFO` | Logging verbosity (`DEBUG` / `INFO` / `WARNING` / `ERROR`) |

---

## 🧪 Running Tests

```bash
# Run the full test suite with verbose output
python -m pytest -v
```

Expected output:

```
18 passed in 2.34s
```

**Unit tests** (`tests/test_analytics.py`): validate Hill-equation fits, regression models, baseline correction, peak detection, IQR/Z-score outlier detection, PCA variance ratios, and ANOVA significance.

**Integration tests** (`tests/test_api.py`): validate every REST endpoint — file upload, 4 analysis routes, 2 export routes, sample data loading, and 404 handling.

---

## 📡 REST API Reference

### Data Ingestion

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/upload` | Upload CSV or Excel file. Returns columns, types, and row data. |
| `GET` | `/api/sample/{name}` | Load a bundled sample dataset. Names: `dose_response`, `spectroscopy`, `high_dim_cells`, `batch_trends` |

### Scientific Analysis

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/analyze/dose-response` | Fits 4-parameter Hill equation. Returns EC₅₀, Hill slope, R², smooth curve. |
| `POST` | `/api/analyze/spectroscopy` | Baseline subtraction + peak detection. Returns corrected signal and peak positions. |
| `POST` | `/api/analyze/pca` | PCA on selected numeric features. Returns scores, loadings, variance ratios. |
| `POST` | `/api/analyze/trend` | Regression fitting + outlier detection. Returns fit parameters and flagged row indices. |
| `POST` | `/api/analyze/stats` | ANOVA / t-test on grouped data. Returns summaries, statistic, p-value, pairwise comparisons. |

### Export

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/export/workflow` | Returns a self-contained Python script reproducing the current analysis. |
| `POST` | `/api/export/pdf` | Generates and streams a PDF report with embedded charts and statistics tables. |

Interactive API docs available at **http://localhost:8000/docs** (Swagger UI).

---

## 🔬 Sample Datasets

| File | Rows | Description |
|---|---|---|
| `dose_response.csv` | 13 | Compound A/B/C concentration-viability data for sigmoidal curve fitting |
| `spectroscopy.csv` | 401 | Samples A/B/C spectra (400–800 nm) with baseline drift and overlapping peaks |
| `high_dim_cells.csv` | 150 | Cellular morphology metrics (area, perimeter, fluorescence, motility) across 3 treatment groups |
| `batch_trends.csv` | 147 | Bioreactor pH, temperature, DO%, biomass across 3 batches with injected sensor anomalies |

---

## 🤝 Contributing

1. Fork the repository and create a feature branch: `git checkout -b feat/my-feature`
2. Make changes and ensure tests pass: `python -m pytest -v`
3. Commit with a clear message: `git commit -m "feat: add XYZ analysis module"`
4. Open a pull request against `main`

**Code style**: this project uses **Ruff** (linting) and **Black** (formatting) configured in `pyproject.toml`. Run before committing:

```bash
pip install ruff black
ruff check .
black .
```

---

## 📄 License

MIT License — see `LICENSE` for details.
