"""NutriTrace AI: orchestrate the 13 synthetic demonstration nodes."""
import argparse

from workflow_components import (
    SCENARIOS,
    NODES,
    investigation_trigger,
    water_quality_data,
    satellite_imagery,
    rainfall_data,
    streamflow_data,
    land_use_agriculture,
    watershed_terrain,
    align_inputs,
    assess_anomaly,
    rank_sources,
    assess_uncertainty,
    plan_sampling,
    write_investigation_report,
)


def run_workflow(output_dir="outputs", scenario="elevated"):
    """Run every workflow node in order and return the investigation report."""
    request = investigation_trigger(scenario)
    water_quality = water_quality_data(scenario)
    satellite = satellite_imagery()
    rainfall = rainfall_data()
    streamflow = streamflow_data()
    land_use = land_use_agriculture(scenario)
    terrain = watershed_terrain()
    aligned = align_inputs(
        request, water_quality, satellite, rainfall, streamflow, land_use, terrain
    )
    model = assess_anomaly(aligned["water_quality"], aligned["satellite"], output_dir)
    source_ranking = rank_sources(land_use)
    uncertainty = assess_uncertainty(model)
    sampling_plan = plan_sampling(model["candidate_anomaly"])
    return write_investigation_report(
        request, aligned, model, source_ranking, uncertainty, sampling_plan, output_dir
    )


def main():
    parser = argparse.ArgumentParser(description="Synthetic NutriTrace AI demo")
    parser.add_argument("--scenario", choices=SCENARIOS, default="elevated")
    parser.add_argument("--output-dir", default="outputs")
    args = parser.parse_args()
    try:
        run_workflow(args.output_dir, args.scenario)
    except ValueError as error:
        parser.exit(2, f"DATA QUALITY ERROR: {error}\n")


if __name__ == "__main__":
    main()
