"""Unit tests for every disposable node plus the N09 adapter and orchestration.

Run alongside test_rsatsimodel.py. Model calls are mocked for unit isolation;
the actual pinned package is exercised by its contract tests and demo workflow.
"""
import csv
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import workflow_components as c
from rsatsi_adapter import synthetic_calibration_records
from run_workflow import run_workflow

MODEL = {
    "package": "RSATSIModel==2.5.1", "data_origin": "synthetic only",
    "predicted_chlorophyll_a_ug_l": 19.8, "remote_sensing_atsi_0_100": 55.0,
    "remote_sensing_atsi_class": "UNIT_TEST_STUB", "field_validated": False,
}

def inputs():
    return [c.investigation_trigger(), c.water_quality_data(), c.satellite_imagery(),
            c.rainfall_data(), c.streamflow_data(), c.land_use_agriculture(), c.watershed_terrain()]


class TestComponents(unittest.TestCase):
    def test_n01_trigger(self):
        request = c.investigation_trigger("normal")
        self.assertEqual(request["scenario"], "normal")
        self.assertEqual(request["mode"], "SYNTHETIC_DEMONSTRATION")
        with self.assertRaises(ValueError):
            c.investigation_trigger("unknown")

    def test_n02_water_quality(self):
        baseline = c.water_quality_data()
        self.assertGreater(baseline["current_phosphorus_mg_l"], baseline["baseline_phosphorus_mg_l"])
        self.assertLess(c.water_quality_data("normal")["current_phosphorus_mg_l"],
                        2 * baseline["baseline_phosphorus_mg_l"])
        self.assertEqual(c.water_quality_data("invalid_data")["baseline_phosphorus_mg_l"], 0)

    def test_n03_imagery(self):
        band = c.satellite_imagery()
        self.assertEqual(len(band["reflectance_bands"]), 11)
        self.assertTrue(all(0 <= x <= 1 for x in band["reflectance_bands"]))
        self.assertIn("synthetic", band["source"])

    def test_n04_rainfall(self):
        series = c.rainfall_data()["daily_mm"]
        self.assertEqual(len(series), 5)
        self.assertTrue(all(x >= 0 for x in series))

    def test_n05_streamflow(self):
        q = c.streamflow_data()
        self.assertGreater(q["current_m3_s"], q["baseline_m3_s"])

    def test_n06_land_use(self):
        self.assertEqual(sum(c.land_use_agriculture().values()), 100)
        self.assertEqual(sum(c.land_use_agriculture("urban_context").values()), 100)
        self.assertGreater(c.land_use_agriculture("urban_context")["urban_pct"], 50)

    def test_n07_terrain(self):
        terrain = c.watershed_terrain()
        self.assertGreater(terrain["drainage_area_km2"], 0)
        self.assertGreaterEqual(terrain["mean_slope_pct"], 0)

    def test_n08_alignment_and_validation(self):
        args = inputs()
        aligned = c.align_inputs(*args)
        self.assertEqual(aligned["water_quality"], args[1])
        self.assertEqual(aligned["satellite"], args[2])
        self.assertEqual(aligned["terrain"], args[6])

    def test_n08_rejects_invalid_input(self):
        for position, key, value in [
            (1, "baseline_nitrate_mg_l", 0),
            (1, "current_phosphorus_mg_l", float("nan")),
            (1, "current_nitrate_mg_l", None),
            (2, "reflectance_bands", [0.1]),
            (3, "daily_mm", []),
            (4, "current_m3_s", -1),
            (5, "agriculture_pct", 99),
            (6, "mean_slope_pct", -1),
        ]:
            with self.subTest(key=key):
                args = inputs()
                args[position][key] = value
                with self.assertRaises(ValueError):
                    c.align_inputs(*args)

    def test_n09_calibration_records_preserve_investigation(self):
        water, sat = c.water_quality_data(), c.satellite_imagery()
        records = synthetic_calibration_records(water, sat)
        self.assertEqual(Counter(row["SPLIT"] for row in records),
                         {"TRAIN": 60, "TEST": 15, "INDEPENDENT": 15})
        self.assertEqual(records[-1]["SITE"], "INVESTIGATION_DEMO")
        self.assertEqual(records[-1]["CHL"], water["chlorophyll_a_ug_l"])
        self.assertEqual(records[-1]["SAL"], water["salinity_psu"])
        self.assertEqual([records[-1][f"Rhow_{i}"] for i in range(1, 12)],
                         sat["reflectance_bands"])
        with self.assertRaises(ValueError):
            synthetic_calibration_records(water, {"reflectance_bands": [0.2]})

    @patch("workflow_components.run_rsatsi_model", return_value=MODEL)
    def test_n09_model_and_rule_screen_are_separate(self, mocked):
        satellite = c.satellite_imagery()
        result = c.assess_anomaly(c.water_quality_data(), satellite, "out")
        mocked.assert_called_once_with(c.water_quality_data(), satellite, "out")
        self.assertTrue(result["candidate_anomaly"])
        self.assertTrue(result["trained_model_used"])
        self.assertEqual(result["rsatsi"]["remote_sensing_atsi_0_100"], 55)
        normal = c.assess_anomaly(c.water_quality_data("normal"), satellite, "out")
        self.assertFalse(normal["candidate_anomaly"])

    def test_n10_source_ranking_is_context_only(self):
        self.assertEqual(c.rank_sources(c.land_use_agriculture())[0]["category"], "Agricultural runoff")
        self.assertEqual(c.rank_sources(c.land_use_agriculture("urban_context"))[0]["category"], "Urban runoff")
        self.assertEqual(sum(x["illustrative_priority"] for x in c.rank_sources(c.land_use_agriculture())), 100)

    def test_n11_uncertainty(self):
        u = c.assess_uncertainty({"rsatsi": MODEL})
        self.assertFalse(u["source_attribution_validated"])
        self.assertFalse(u["rsatsi_field_validated"])
        self.assertFalse(u["nutrient_screen_validated"])

    def test_n12_sampling(self):
        self.assertIn("upstream and downstream", c.plan_sampling(True)[0])
        self.assertEqual(c.plan_sampling(False), ["Continue routine monitoring."])

    @patch("workflow_components.run_rsatsi_model", return_value=MODEL)
    def test_n13_report_contract(self, mocked):
        args = inputs()
        aligned = c.align_inputs(*args)
        model = c.assess_anomaly(args[1], args[2], "out")
        with tempfile.TemporaryDirectory() as folder:
            report = c.write_investigation_report(args[0], aligned, model, c.rank_sources(args[5]),
                        c.assess_uncertainty(model), c.plan_sampling(True), folder)
            disk = json.loads((Path(folder) / "nutritrace_demo_report.json").read_text())
            self.assertEqual(report, disk)
            self.assertEqual(len(disk["completed_nodes"]), 13)
            self.assertFalse(disk["alert"]["sent_to_external_agency"])
            with (Path(folder) / "nutritrace_demo_summary.csv").open() as f:
                row = next(csv.DictReader(f))
            self.assertEqual(float(row["rsatsi_remote_sensing_atsi_0_100"]), 55)

    @patch("workflow_components.run_rsatsi_model", return_value=MODEL)
    def test_orchestration_scenarios(self, mocked):
        for scenario, alert in [
            ("elevated", "SIMULATED REVIEW REQUIRED"),
            ("normal", "NO SIMULATED ANOMALY"),
            ("urban_context", "SIMULATED REVIEW REQUIRED"),
        ]:
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as folder:
                r = run_workflow(folder, scenario)
                self.assertEqual(r["investigation"]["scenario"], scenario)
                self.assertEqual(r["alert"]["status"], alert)
                self.assertEqual(len(r["completed_nodes"]), 13)
        self.assertEqual(mocked.call_count, 3)

    @patch("workflow_components.run_rsatsi_model")
    def test_invalid_input_stops_before_model_or_report(self, mocked):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, "greater than zero"):
                run_workflow(folder, "invalid_data")
            mocked.assert_not_called()
            self.assertFalse((Path(folder) / "nutritrace_demo_report.json").exists())


if __name__ == "__main__":
    unittest.main()
