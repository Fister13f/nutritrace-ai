"""Independently callable components of the synthetic NutriTrace workflow."""
import csv
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from rsatsi_adapter import run_rsatsi_model

NODES = [
    "N01 Investigation Trigger",
    "N02 Water-Quality Data",
    "N03 Satellite Imagery",
    "N04 Rainfall Data",
    "N05 Streamflow Data",
    "N06 Land Use / Agriculture",
    "N07 Watershed / Terrain",
    "N08 GIS Alignment / Segmentation",
    "N09 AI Model Training / Loading",
    "N10 Source Attribution / Ranking",
    "N11 Uncertainty Assessment",
    "N12 Sampling Plan",
    "N13 Investigation Report",
]



SCENARIOS = ("elevated", "normal", "urban_context", "invalid_data")


def investigation_trigger(scenario="elevated"):
    """N01: predefined investigation request."""
    if scenario not in SCENARIOS:
        raise ValueError(f"Unknown synthetic scenario: {scenario}")
    request = {
        "scenario": scenario,
        "waterbody_id": "OWASCO-INLET-DEMO",
        "latitude": 42.71,
        "longitude": -76.42,
        "mode": "SYNTHETIC_DEMONSTRATION",
    }
    return request


def water_quality_data(scenario="elevated"):
    """N02: synthetic water-quality measurements."""
    water_quality = {
        "baseline_phosphorus_mg_l": 0.035,
        "current_phosphorus_mg_l": 0.105,
        "baseline_nitrate_mg_l": 1.2,
        "current_nitrate_mg_l": 2.4,
        "chlorophyll_a_ug_l": 22.0,
        "salinity_psu": 0.2,
    }
    if scenario == "normal":
        water_quality.update(current_phosphorus_mg_l=0.039,
                             current_nitrate_mg_l=1.3,
                             chlorophyll_a_ug_l=12.5)
    elif scenario == "invalid_data":
        water_quality["baseline_phosphorus_mg_l"] = 0.0
    return water_quality


def satellite_imagery():
    """N03: synthetic satellite reflectance measurements."""
    satellite = {
        "reflectance_bands": [
            round(0.004 + band * 0.0009 + (17 * (band + 3) % 29) * 0.00015 + 0.000037, 6)
            for band in range(1, 12)
        ],
        "source": "synthetic, not Landsat or Sentinel",
    }
    return satellite


def rainfall_data():
    """N04: simulated daily precipitation."""
    rainfall = {
        "daily_mm": [0.0, 1.2, 5.0, 27.0, 12.0]
    }
    return rainfall


def streamflow_data():
    """N05: simulated streamflow."""
    streamflow = {
        "baseline_m3_s": 2.0,
        "current_m3_s": 5.0,
    }
    return streamflow


def land_use_agriculture(scenario="elevated"):
    """N06: hypothetical land-use classifications."""
    land_use = {
        "agriculture_pct": 60,
        "urban_pct": 10,
        "forest_and_other_pct": 30,
    }
    if scenario == "urban_context":
        land_use = {"agriculture_pct": 15, "urban_pct": 70, "forest_and_other_pct": 15}
    return land_use


def watershed_terrain():
    """N07: hypothetical watershed characteristics."""
    terrain = {
        "drainage_area_km2": 100.0,
        "mean_slope_pct": 5.0,
    }
    return terrain


def align_inputs(request, water_quality, satellite, rainfall, streamflow, land_use, terrain):
    """N08: combine observations into an aligned dataset."""
    aligned = {
        "waterbody_id": request["waterbody_id"],
        "water_quality": water_quality,
        "satellite": satellite,
        "rainfall": rainfall,
        "streamflow": streamflow,
        "land_use": land_use,
        "terrain": terrain,
    }

    def finite_nonnegative(value, field):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f"Invalid or missing {field}: expected a finite nonnegative number")

    for key in ("baseline_phosphorus_mg_l", "current_phosphorus_mg_l",
                "baseline_nitrate_mg_l", "current_nitrate_mg_l",
                "chlorophyll_a_ug_l", "salinity_psu"):
        finite_nonnegative(water_quality.get(key), key)
    for key in ("baseline_phosphorus_mg_l", "baseline_nitrate_mg_l"):
        if water_quality[key] == 0:
            raise ValueError(f"{key} must be greater than zero for the ratio screen")
    for key in ("baseline_m3_s", "current_m3_s"):
        finite_nonnegative(streamflow.get(key), key)
    bands = satellite.get("reflectance_bands", [])
    if len(bands) != 11:
        raise ValueError("Exactly eleven reflectance bands are required")
    for x in bands:
        finite_nonnegative(x, "reflectance band")
    rain = rainfall.get("daily_mm", [])
    if not rain:
        raise ValueError("Rainfall series cannot be empty")
    for x in rain:
        finite_nonnegative(x, "rainfall")
    for key in ("agriculture_pct", "urban_pct", "forest_and_other_pct"):
        finite_nonnegative(land_use.get(key), key)
    if not math.isclose(sum(land_use.values()), 100):
        raise ValueError("Land-use percentages must total 100")
    for key in ("drainage_area_km2", "mean_slope_pct"):
        finite_nonnegative(terrain.get(key), key)
    return aligned


def assess_anomaly(water_quality, satellite, output_dir):
    """N09: run RSATSIModel and a separate illustrative nutrient screen."""
    rsatsi = run_rsatsi_model(water_quality, satellite, output_dir)
    # The nutrient-ratio rule is separate from RS-ATSI and is not validated.
    phosphorus_ratio = (
        water_quality["current_phosphorus_mg_l"]
        / water_quality["baseline_phosphorus_mg_l"]
    )

    nitrate_ratio = (
        water_quality["current_nitrate_mg_l"]
        / water_quality["baseline_nitrate_mg_l"]
    )

    anomaly = phosphorus_ratio >= 2.0 or nitrate_ratio >= 2.0

    risk_score = min(
        100, round(20 * phosphorus_ratio + 10 * nitrate_ratio)
    )

    model = {
        "type": "synthetic RSATSIModel execution plus independent nutrient-ratio screen",
        "trained_model_used": True,
        "rsatsi": rsatsi,
        "phosphorus_ratio": round(phosphorus_ratio, 2),
        "nitrate_ratio": round(nitrate_ratio, 2),
        "illustrative_risk_score_0_100": risk_score,
        "candidate_anomaly": anomaly,
    }
    return model


def rank_sources(land_use):
    """N10: illustrative source screening."""
    # These rankings do NOT establish pollution sources.
    source_ranking = sorted(
        [
            {
                "category": "Agricultural runoff",
                "illustrative_priority": land_use["agriculture_pct"],
            },
            {
                "category": "Urban runoff",
                "illustrative_priority": land_use["urban_pct"],
            },
            {
                "category": "Other land cover",
                "illustrative_priority": land_use["forest_and_other_pct"],
            },
        ],
        key=lambda item: item["illustrative_priority"],
        reverse=True,
    )
    return source_ranking


def assess_uncertainty(model):
    """N11: uncertainty assessment."""
    uncertainty = {
        "confidence": "NOT ESTABLISHED",
        "reason": (
            "Synthetic data; no external validation or live sensors"
        ),
        "source_attribution_validated": False,
        "rsatsi_field_validated": model["rsatsi"]["field_validated"],
        "nutrient_screen_validated": False,
    }
    return uncertainty


def plan_sampling(anomaly):
    """N12: proposed confirmatory sampling."""
    if anomaly:
        sampling_plan = [
            "Collect upstream and downstream grab samples "
            "for total phosphorus and nitrate.",
            "Record discharge and recent precipitation.",
            "Confirm laboratory results before regulatory interpretation.",
        ]
    else:
        sampling_plan = ["Continue routine monitoring."]
    return sampling_plan


def write_investigation_report(request, aligned, model, source_ranking, uncertainty, sampling_plan, output_dir):
    """N13: produce a simulated investigation report."""
    anomaly = model["candidate_anomaly"]
    phosphorus_ratio = model["phosphorus_ratio"]
    nitrate_ratio = model["nitrate_ratio"]
    risk_score = model["illustrative_risk_score_0_100"]
    report = {
        "title": "NutriTrace AI Synthetic Investigation Report",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "disclaimer": (
            "DEMONSTRATION ONLY. No real nutrient event was detected."
        ),
        "investigation": request,
        "completed_nodes": NODES,
        "aligned_inputs": aligned,
        "model_assessment": model,
        "source_screening": source_ranking,
        "uncertainty": uncertainty,
        "sampling_plan": sampling_plan,
        "alert": {
            "status": (
                "SIMULATED REVIEW REQUIRED"
                if anomaly
                else "NO SIMULATED ANOMALY"
            ),
            "sent_to_external_agency": False,
        },
    }

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    json_file = output_path / "nutritrace_demo_report.json"
    csv_file = output_path / "nutritrace_demo_summary.csv"

    json_file.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    with csv_file.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "waterbody_id",
            "phosphorus_ratio",
            "nitrate_ratio",
            "illustrative_risk_score",
            "rsatsi_predicted_chlorophyll_a_ug_l",
            "rsatsi_remote_sensing_atsi_0_100",
            "rsatsi_remote_sensing_atsi_class",
            "simulated_alert",
        ])
        writer.writerow([
            request["waterbody_id"],
            round(phosphorus_ratio, 2),
            round(nitrate_ratio, 2),
            risk_score,
            model["rsatsi"]["predicted_chlorophyll_a_ug_l"],
            model["rsatsi"]["remote_sensing_atsi_0_100"],
            model["rsatsi"]["remote_sensing_atsi_class"],
            report["alert"]["status"],
        ])

    print("NutriTrace synthetic workflow completed: 13/13 nodes")
    print("Alert:", report["alert"]["status"])
    print("Report:", json_file)
    print("Summary:", csv_file)

    return report
