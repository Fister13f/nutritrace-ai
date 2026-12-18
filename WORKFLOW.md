# NutriTrace AI workflow regeneration instructions

## Purpose and constraints

Reconstruct the implemented 13-node synthetic investigation workflow using Python 3.12. Use only invented data; do not connect to live sensors, EPA/USGS/NOAA services, a language model, or an external reporting agency. Keep the existing RSATSIModel 2.5.1 public contract tests in `test_rsatsimodel.py`; pin all requirements as specified in `requirements.txt`. Build a single deterministic-input entry point `run_workflow.py` (the report generation timestamp and model training may vary). Use ordinary named Python functions, with N09 adapter code in `rsatsi_adapter.py` and node functions in `workflow_components.py`.

## Node functions, inputs and outputs

| Node | Function (ordered call) | Inputs and output contract |
|---|---|---|
| N01 | `investigation_trigger(scenario)` | Validate scenario against elevated, normal, urban_context, invalid_data. Return scenario, waterbody_id OWASCO-INLET-DEMO, latitude 42.71, longitude -76.42, mode SYNTHETIC_DEMONSTRATION. |
| N02 | `water_quality_data(scenario)` | Return baseline/current phosphorus (0.035/0.105 mg/L), nitrate (1.2/2.4 mg/L), chlorophyll-a 22.0 µg/L and salinity 0.2 PSU. Normal: current P 0.039, nitrate 1.3, chlorophyll-a 12.5. Invalid: baseline P 0.0. |
| N03 | `satellite_imagery()` | Return eleven synthetic reflectance bands. For band b=1..11 use round(0.004 + b*0.0009 + (17*(b+3) % 29)*0.00015 + 0.000037, 6). Include source description; no actual imagery. |
| N04 | `rainfall_data()` | Return daily_mm [0.0, 1.2, 5.0, 27.0, 12.0]. |
| N05 | `streamflow_data()` | Return baseline_m3_s 2.0 and current_m3_s 5.0. |
| N06 | `land_use_agriculture(scenario)` | Return agriculture_pct 60, urban_pct 10, forest_and_other_pct 30. Urban_context: 15, 70, 15. |
| N07 | `watershed_terrain()` | Return drainage_area_km2 100 and mean_slope_pct 5. |
| N08 | `align_inputs(request, water_quality, satellite, rainfall, streamflow, land_use, terrain)` | Assemble one nested dictionary keyed by waterbody_id and each data source. Validate all numeric inputs as finite and nonnegative, positive nutrient baselines, exactly 11 bands, nonempty rainfall, land-use percentages totaling 100. Raise ValueError before model/report on invalid data. This is synthetic alignment, not geospatial processing. |
| N09 | `assess_anomaly(aligned["water_quality"], aligned["satellite"], output_dir)` | Call the real RSATSI adapter below. Independently calculate current/baseline phosphorus and nitrate, candidate_anomaly if either ratio >=2, illustrative_risk_score_0_100=min(100, round(20*P_ratio+10*N_ratio)). Return ratios rounded to 2 decimals, rule score, candidate_anomaly, trained_model_used true, type description and nested rsatsi results. Never interpret the rule score as an ATSI result or field-validated regulatory threshold. |
| N10 | `rank_sources(land_use)` | Return descending list of Agricultural runoff, Urban runoff and Other land cover with corresponding illustrative_priority percentages. No causal attribution. |
| N11 | `assess_uncertainty(model)` | Return NOT ESTABLISHED confidence, synthetic-data rationale, false source_attribution_validated, false rsatsi_field_validated, false nutrient_screen_validated. |
| N12 | `plan_sampling(model["candidate_anomaly"])` | If true, recommend upstream/downstream total phosphorus and nitrate grab samples, recent precipitation and discharge recording, and lab confirmation before regulatory interpretation. Otherwise recommend routine monitoring. |
| N13 | `write_investigation_report(request, aligned, model, source_ranking, uncertainty, sampling_plan, output_dir)` | Create output directory, write the report JSON and one-row CSV described below; return report dictionary. Print completion status and output paths. No external alert transmission. |

## Real RSATSI model adapter (N09)

1. Implement `synthetic_calibration_records(water_quality, satellite)`. For i=0 through 88, generate CHL=2+(i*7%37)+i*0.013; SAL=0.1+(i%7)*0.12 when i%3==0, otherwise 6+(i*3%29). SITE=Synthetic_{i%5}; SEASON cyclic Winter/Spring/Summer/Autumn; ZONE cyclic Upper/Middle/Lower; SPLIT is TRAIN for i<60, TEST for 60<=i<75, and INDEPENDENT otherwise. Each record has Rhow_1..Rhow_11 given by 0.004 + b*0.0009 + (i*(b+3)%29)*0.00015.
2. Validate investigation CHL, SAL and bands as finite nonnegative values, exactly 11 bands. Append the actual aligned synthetic observation as the 90th row with SITE INVESTIGATION_DEMO, Autumn, Lower, INDEPENDENT. This yields 60 training, 15 test, 15 independent fixtures (not evidence of real independent field validation).
3. Implement `run_rsatsi_model(water_quality, satellite, output_dir)`: save the 90 rows to `output_dir/rsatsi/synthetic_model_input.csv`. Call public `atsimodel.rs_core.run_rs_atsi_pipeline(input_file=..., output_dir=.../rsatsi/model_results, target_col="CHL", sal_col="SAL", site_col="SITE", season_col="SEASON", zone_col="ZONE")`.
4. Select the investigation row from result["predictions_all"] using SITE when supplied or matching CHL and SAL otherwise. Require exactly one match. Read CHL_RS, ATSI_RS, ATSI_RS_CLASS and DATASET. Require finite prediction and ATSI in 0–100. Return package, data_origin, training/test/independent row counts, investigation_site, model_reported_dataset, predicted_chlorophyll_a_ug_l, remote_sensing_atsi_0_100, remote_sensing_atsi_class, field_validated=false and relative artifact paths.
5. Do not use a silent fallback if the dependency or model fails. Report execution failure. Use a stub only for isolated unit tests; the CI demo must call the actual pinned package.

## Report contract

`nutritrace_demo_report.json`: title, generated_at_utc (timezone-aware UTC ISO), disclaimer DEMONSTRATION ONLY, investigation, completed_nodes (ordered 13 names), aligned_inputs, model_assessment, source_screening, uncertainty, sampling_plan, alert. Alert status is SIMULATED REVIEW REQUIRED when the nutrient rule flags an anomaly; otherwise NO SIMULATED ANOMALY. Always set sent_to_external_agency=false.

`nutritrace_demo_summary.csv` header: waterbody_id, phosphorus_ratio, nitrate_ratio, illustrative_risk_score, rsatsi_predicted_chlorophyll_a_ug_l, rsatsi_remote_sensing_atsi_0_100, rsatsi_remote_sensing_atsi_class, simulated_alert.

The RSATSI adapter also produces its input CSV and package-generated result files under `rsatsi/`.

## Run and verify

Install with `python -m pip install -r requirements.txt`. Run `python run_workflow.py` for the default elevated scenario. The CLI accepts `--scenario` and `--output-dir`; default is `outputs`. For invalid_data raise ValueError, print DATA QUALITY ERROR and exit 2 before model/report; use a fresh output directory. Run `python -m pytest -v` for the component and package contract tests (use MPLBACKEND=Agg on headless runners). CI must install dependencies, run tests and execute real-model elevated, normal, urban_context scenarios and the rejection check, verify outputs, and upload reports. No secrets are needed.

Expected cases: elevated -> review required; normal -> no anomaly; urban_context -> review required with urban context ranked first; invalid_data -> explicit rejection, no new investigation report. None confirms a pollution source. Keep all generated outputs and private data out of version control. See [ARCHITECTURE.md](ARCHITECTURE.md) for the implementation-matched diagram.
