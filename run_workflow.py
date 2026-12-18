"""NutriTrace AI: orchestrate the 13 synthetic demonstration nodes."""
from workflow_components import (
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


def run_workflow(output_dir="outputs"):
    """Run every workflow node in order and return the investigation report."""
    request = investigation_trigger()
    water_quality = water_quality_data()
    satellite = satellite_imagery()
    rainfall = rainfall_data()
    streamflow = streamflow_data()
    land_use = land_use_agriculture()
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


if __name__ == "__main__":
    run_workflow()
