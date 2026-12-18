# WORKFLOW.md: how the NutriTrace AI workflow runs, in plain language

This file describes, step by step, what `run_workflow.py` does today. It is written
for people first, and it should be detailed enough that the glue script can be
regenerated from it. If this file and `run_workflow.py` disagree, decide which one
is right and correct the other.

> **Draft written by a peer reviewer.** It describes the code at commit `093d345`
> (November 22, 2026). Every line marked **[Owner to confirm]** is something the
> reviewer could not confirm from the repository. Please correct or delete each one.

## What the workflow is

A synthetic, non-operational demonstration of a 13-step nutrient investigation for
one waterbody. Every input value is fixed in the code. It does not call any outside
data service, it does not use `RSATSIModel` or any other trained model, and it
sends no alert to anyone.

The README describes the planned full system (live EPA, Landsat/Sentinel, NOAA,
USGS and USDA data, GeoPandas, `RSATSIModel`, an HTML dashboard and PDF briefs).
This file describes only what the code does now.

## Component types

The repository does not say which steps are atomic protocols and which are
disposable components. The README calls N09 "AP-01", which may mean that the
`RSATSIModel` modelling step is meant to be the atomic protocol.
**[Owner to confirm: the type of each step below. Today, every step is a few lines
inside `run_workflow()`, and none of them calls `RSATSIModel`.]**

## Inputs

The user gives nothing: the investigation request is fixed in the code.
The workflow reads no files. It needs only the Python standard library.

**[Owner to confirm: which Python version you support. The test workflow uses
Python 3.12 and the demo workflow uses Python 3.11.]**

## Steps

Each step below is one node of the README's 13 nodes. All values are fixed
synthetic values.

1. **N01 Investigation trigger.** Create the request: waterbody ID
   `OWASCO-INLET-DEMO`, latitude 42.71, longitude -76.42, mode
   `SYNTHETIC_DEMONSTRATION`.
   **[Owner to confirm: in the planned system, who fills in this request
   (the README mentions a web interface).]**

2. **N02 Water-quality data.** Set baseline and current total phosphorus
   (0.035 and 0.105 mg/L), baseline and current nitrate (1.2 and 2.4 mg/L) and
   chlorophyll-a (22.0 µg/L).

3. **N03 Satellite imagery.** Set 11 reflectance values, from 0.03 rising by
   0.007 per band, rounded to 4 decimals, labelled "synthetic, not Landsat or
   Sentinel".

4. **N04 Rainfall data.** Set five daily precipitation values: 0.0, 1.2, 5.0,
   27.0 and 12.0 mm.

5. **N05 Streamflow data.** Set baseline and current streamflow: 2.0 and
   5.0 m³/s.

6. **N06 Land use / agriculture.** Set land-use shares: agriculture 60%,
   urban 10%, forest and other 30%.

7. **N07 Watershed / terrain.** Set drainage area 100.0 km² and mean slope 5.0%.

8. **N08 GIS alignment.** Put the outputs of N01 to N07 together in one
   dictionary keyed by the waterbody ID. Then check the inputs:
   - the land-use shares must add up to 100;
   - current phosphorus, baseline phosphorus and current streamflow must be
     finite and not negative.

   If either check fails, **stop the run** (the code uses `assert`, so the run
   ends with an `AssertionError` and writes nothing).
   **[Owner to confirm: whether a failed check should stop the run, as now, or
   write a report that says the inputs were invalid.]**

9. **N09 Model assessment.** This is a rule, not a trained model.
   - phosphorus ratio = current phosphorus / baseline phosphorus;
   - nitrate ratio = current nitrate / baseline nitrate;
   - **candidate anomaly** is true if either ratio is 2.0 or more;
   - illustrative risk score = 20 × phosphorus ratio + 10 × nitrate ratio,
     rounded to a whole number and capped at 100.

   Record the type as "illustrative rule-based placeholder" and
   `trained_model_used` as false, with both ratios rounded to 2 decimals.
   **[Owner to confirm: where the risk score's weights (20 and 10) and the 2.0
   anomaly cut-off come from.]**

10. **N10 Source screening.** Make three categories (agricultural runoff, urban
    runoff, other land cover), give each its land-use share from N06 as its
    "illustrative priority", and sort them from highest to lowest. This ranking
    does not establish pollution sources.

11. **N11 Uncertainty assessment.** Record confidence as "NOT ESTABLISHED", the
    reason "Synthetic data; no external validation or live sensors", and
    `source_attribution_validated` as false. Nothing is calculated.

12. **N12 Sampling plan.** A rule decides the plan:
    - if a candidate anomaly was found in N09, list three steps: collect upstream
      and downstream grab samples for total phosphorus and nitrate; record
      discharge and recent precipitation; confirm laboratory results before
      regulatory interpretation;
    - otherwise, list one step: continue routine monitoring.

13. **N13 Investigation report.** Build the report: title, the time it was made
    (UTC), the disclaimer "DEMONSTRATION ONLY. No real nutrient event was
    detected.", the request, the list of 13 completed nodes, the aligned inputs,
    the model assessment, the source screening, the uncertainty, the sampling plan
    and an alert. The alert status is "SIMULATED REVIEW REQUIRED" if a candidate
    anomaly was found and "NO SIMULATED ANOMALY" otherwise; `sent_to_external_agency`
    is always false.

## Outputs

Write two files to the output folder (default `outputs/`), creating it if needed:

| File | Contents |
|---|---|
| `nutritrace_demo_report.json` | the whole report from N13, indented by 2 spaces, UTF-8 |
| `nutritrace_demo_summary.csv` | one header row and one data row: `waterbody_id`, `phosphorus_ratio`, `nitrate_ratio`, `illustrative_risk_score`, `simulated_alert` |

Both files match the patterns in `.gitignore` (`*.json`, `*.csv`), so they are
never committed. On GitHub, the "Run NutriTrace Demo" workflow uploads them as the
artifact `nutritrace-demo-reports`.

The report's top-level keys, in order, are: `title`, `generated_at_utc` (ISO
format), `disclaimer`, `investigation`, `completed_nodes`, `aligned_inputs`,
`model_assessment`, `source_screening`, `uncertainty`, `sampling_plan` and `alert`.
The anomaly cut-off is applied to the unrounded ratios; the ratios are rounded to
2 decimals only when they are written out.

Then print four lines:

```text
NutriTrace synthetic workflow completed: 13/13 nodes
Alert: <alert status>
Report: <path of the JSON file>
Summary: <path of the CSV file>
```

Return the report dictionary.

With the fixed values, the result is always: phosphorus ratio 3.0, nitrate ratio
2.0, risk score 80, alert "SIMULATED REVIEW REQUIRED", and the three-step sampling
plan.

## Who reviews the result

No person reviews or approves anything inside the run.
**[Owner to confirm: who would act on "SIMULATED REVIEW REQUIRED" in the planned
system, and at which step they would review or approve the report.]**

## How to run it

```bash
python run_workflow.py
```

## Function the tests call

`run_workflow(output_dir="outputs")` runs steps 1 to 13, writes the two files and
returns the report dictionary.
**[Owner to confirm: no test calls `run_workflow()` yet; `test_rsatsimodel.py`
tests the `RSATSIModel` package on its own.]**
