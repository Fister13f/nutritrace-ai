"""N09: train and exercise the pinned RSATSIModel on invented data only.

The training/test/independent data are not measurements and cannot establish
field performance, freshwater suitability, or pollution-source attribution.
"""
import math
from pathlib import Path


def synthetic_calibration_records(water_quality, satellite):
    """Return 89 invented calibration/validation rows and one investigation row."""
    records = []
    for i in range(89):
        group = "TRAIN" if i < 60 else "TEST" if i < 75 else "INDEPENDENT"
        row = {
            "CHL": float(2.0 + (i * 7 % 37) + i * 0.013),
            "SAL": float(0.1 + (i % 7) * 0.12) if i % 3 == 0 else float(6 + (i * 3 % 29)),
            "SITE": f"Synthetic_{i % 5}",
            "SEASON": ("Winter", "Spring", "Summer", "Autumn")[i % 4],
            "ZONE": ("Upper", "Middle", "Lower")[i % 3],
            "SPLIT": group,
        }
        for band in range(1, 12):
            row[f"Rhow_{band}"] = float(
                0.004 + band * 0.0009 + (i * (band + 3) % 29) * 0.00015
            )
        records.append(row)

    chl = float(water_quality["chlorophyll_a_ug_l"])
    sal = float(water_quality["salinity_psu"])
    bands = [float(value) for value in satellite["reflectance_bands"]]
    if not (math.isfinite(chl) and chl >= 0 and math.isfinite(sal) and sal >= 0):
        raise ValueError("Chlorophyll and salinity must be finite and nonnegative")
    if len(bands) != 11 or not all(math.isfinite(x) and x >= 0 for x in bands):
        raise ValueError("Exactly eleven finite, nonnegative reflectance bands are required")
    case = {
        "CHL": chl, "SAL": sal, "SITE": "INVESTIGATION_DEMO",
        "SEASON": "Autumn", "ZONE": "Lower", "SPLIT": "INDEPENDENT",
    }
    case.update({f"Rhow_{i}": value for i, value in enumerate(bands, 1)})
    records.append(case)
    return records


def run_rsatsi_model(water_quality, satellite, output_dir):
    """Call the actual RS-ATSI pipeline and return case-specific model results."""
    # Lazy imports allow the pure synthetic input generator to be tested separately.
    import pandas as pd
    from atsimodel.rs_core import run_rs_atsi_pipeline

    folder = Path(output_dir) / "rsatsi"
    folder.mkdir(parents=True, exist_ok=True)
    records = synthetic_calibration_records(water_quality, satellite)
    input_path = folder / "synthetic_model_input.csv"
    pd.DataFrame.from_records(records).to_csv(input_path, index=False)
    result = run_rs_atsi_pipeline(
        input_file=str(input_path),
        output_dir=str(folder / "model_results"),
        target_col="CHL", sal_col="SAL", site_col="SITE",
        season_col="SEASON", zone_col="ZONE",
    )
    predictions = result["predictions_all"]
    # Match the investigation observation using the preserved CHL/SAL columns
    # in the documented, already contract-tested predictions table.
    case = records[-1]
    if "SITE" in predictions.columns:
        matches = predictions.loc[predictions["SITE"] == case["SITE"]]
    else:
        matches = predictions.loc[
            predictions["CHL"].astype(float).map(lambda x: math.isclose(x, case["CHL"], abs_tol=1e-8))
            & predictions["SAL"].astype(float).map(lambda x: math.isclose(x, case["SAL"], abs_tol=1e-8))
        ]
    if len(matches) != 1:
        raise RuntimeError("Unable to identify exactly one investigation prediction")
    row = matches.iloc[0]
    predicted_chl = float(row["CHL_RS"])
    atsi = float(row["ATSI_RS"])
    if not (math.isfinite(predicted_chl) and math.isfinite(atsi) and 0 <= atsi <= 100):
        raise RuntimeError("RSATSIModel returned invalid synthetic case results")
    return {
        "package": "RSATSIModel==2.5.1",
        "data_origin": "synthetic only",
        "training_rows": 60,
        "test_rows": 15,
        "independent_rows": 15,
        "investigation_site": case["SITE"],
        "model_reported_dataset": str(row["DATASET"]),
        "predicted_chlorophyll_a_ug_l": predicted_chl,
        "remote_sensing_atsi_0_100": atsi,
        "remote_sensing_atsi_class": str(row["ATSI_RS_CLASS"]),
        "field_validated": False,
        "input_artifact": "rsatsi/synthetic_model_input.csv",
        "model_artifact_directory": "rsatsi/model_results",
    }
