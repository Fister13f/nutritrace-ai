# NutriTrace AI

[![tests](https://github.com/Fister13f/nutritrace-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/Fister13f/nutritrace-ai/actions/workflows/tests.yml)
[![synthetic demo](https://github.com/Fister13f/nutritrace-ai/actions/workflows/run-nutritrace.yml/badge.svg)](https://github.com/Fister13f/nutritrace-ai/actions/workflows/run-nutritrace.yml)

NutriTrace AI is a **synthetic environmental nutrient-source investigation proof of concept**. It combines invented water-quality, reflectance, rainfall, streamflow, land-use and watershed inputs, executes the pinned RSATSIModel, screens nutrient concentration ratios, ranks land-use context, and generates a local investigation report and sampling recommendations. It is not a deployed or validated monitoring system.

## Workflow

All 13 implemented nodes are called by [run_workflow.py](run_workflow.py). They are individually defined in [workflow_components.py](workflow_components.py), with the actual model interface in [rsatsi_adapter.py](rsatsi_adapter.py).

- [Implemented Mermaid wire diagram](ARCHITECTURE.md) — execution order, data dependencies and deployment boundary.
- [Workflow regeneration instructions](WORKFLOW.md) — component interfaces, exact synthetic inputs, algorithm and output contracts.

## Installation and single-command demonstration

Use Python 3.12 and a virtual environment:

```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell instead: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run_workflow.py
```

No accounts, service credentials or live environmental data are required. The model is trained and executed on invented records every run.

The default command runs all 13 nodes and writes:

- `outputs/nutritrace_demo_report.json` — inputs, model assessment, land-use context, uncertainty, sampling plan and a simulated alert.
- `outputs/nutritrace_demo_summary.csv` — nutrient ratios, separate illustrative risk score, actual RSATSI predictions and alert.
- `outputs/rsatsi/synthetic_model_input.csv`, `outputs/rsatsi/model_results/` — invented model inputs and model-generated outputs.

### Alternate scenarios

```bash
python run_workflow.py --scenario normal --output-dir outputs/normal
python run_workflow.py --scenario urban_context --output-dir outputs/urban_context
python run_workflow.py --scenario invalid_data --output-dir outputs/invalid_data
```

| Case | Expected behavior |
|---|---|
| elevated (default) | Simulated review required; agricultural land-use context ranks first |
| normal | No simulated anomaly |
| urban_context | Simulated review required; urban context ranks first (not a confirmed point source) |
| invalid_data | Data-quality error, exit code 2; no model execution or new report |

Use a fresh output directory for each scenario so previous outputs cannot be mistaken for new results.

## Testing and reproducibility

```bash
python -m pytest -v
```

On headless Linux/macOS use `MPLBACKEND=Agg python -m pytest -v`. The component suite (`test_workflow_components.py`) covers all thirteen nodes, validation failures and scenario orchestration. It uses a controlled substitute for the external model only in unit tests. For a standard-library-only local component test, run `python -m unittest -q test_workflow_components`.

The original RSATSI contract suite (`test_rsatsimodel.py`) exercises actual standard and remote-sensing APIs, including output schemas, scores, validation tables, exports, and plots. Two non-strict xfail tests concern unspecified exception contracts for missing CHL or SAL; an XPASS means the installed version raised the expected ValueError, not a failure. The demo Actions workflow separately installs the pinned dependencies, exercises real-model scenarios, validates the reports and uploads the generated artifacts. The tests Actions workflow runs the complete test suite.

## Model interpretation and limitations

- RSATSIModel 2.5.1 runs on 90 invented observations (60 TRAIN, 15 TEST, 15 INDEPENDENT, including the synthetic investigation case). The input is CHL in µg/L, SAL in PSU and eleven synthetic Rhow bands. Output includes predicted chlorophyll-a and remote-sensing ATSI score/class. The synthetic split labels do not establish real predictive accuracy, and field suitability for the target freshwater stream is unverified.
- The nutrient anomaly rule (either ratio at least 2) and illustrative 0–100 ratio-based score are separate from ATSI. Neither is a verified ecological or regulatory threshold.
- Nodes N02–N07 are fixtures, N08 is data assembly/validation rather than raster GIS, and N10 ranks land-cover context only. No causal pollution-source inference, actual sensor readings, live mapping, optimized field routing or external notifications occur.
- The report is an example for human review. It does not confirm a pollution event or identify a responsible party. Real environmental and independent field validation, geographic/hydrologic data integration, appropriate calibration, analytical sampling and responsible stakeholder oversight are necessary before deployment.
- No language model is called. No real/private data, secrets or generated report artifacts belong in version control.

## Tools and references

- RSATSIModel 2.5.1 public package: https://pypi.org/project/RSATSIModel/2.5.1/
- Python, pandas, NumPy, scikit-learn, matplotlib, openpyxl, SciPy, joblib, threadpoolctl and pytest (exact versions in requirements.txt).
- GitHub Actions for automated tests and demonstration artifacts.

The proposed longer-term platform may incorporate physical solar-powered stream sensors, EPA/USGS water-quality observations, Landsat/Sentinel imagery, NOAA meteorology, USGS streamflow, land-cover and terrain data, actual GIS, and field sampling. These are **future capabilities**, not claims about the current implementation.
