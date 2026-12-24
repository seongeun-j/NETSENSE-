"""Run from the extracted package using the dashboard's Flask environment."""
import csv
import unittest
from app import app, DATA_DIR, VERIFICATION_DIR

class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        datasets = self.client.get("/api/datasets").get_json()
        self.full = next(x for x in datasets if x.startswith("full_"))
        self.pilot = next(x for x in datasets if x.startswith("pilot_"))

    def api(self, route, dataset):
        response = self.client.get(route, query_string={"dataset": dataset})
        self.assertEqual(response.status_code, 200, route)
        return response.get_json()

    def test_pages_and_documents(self):
        for route in ("/", "/policy", "/trials", "/timeline", "/logs", "/integrity", "/research"):
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"NETSENSE", response.data)
        for route in ("paper", "process", "reproduction"):
            response = self.client.get("/documents/" + route)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.data.startswith(b"%PDF"))
        self.assertEqual(self.client.get("/documents/readme").status_code, 200)
        self.assertEqual(self.client.get("/documents/unknown").status_code, 404)

    def test_overview_and_integrity(self):
        for dataset, trials, checks, files, validations in (
            (self.full, 60, 12117, 63, 134), (self.pilot, 6, 132, 9, 26)
        ):
            with self.subTest(dataset=dataset):
                result = self.api("/api/overview", dataset)
                self.assertEqual(result["total_trials"], trials)
                self.assertEqual(result["total_checks"], checks)
                self.assertEqual(result["hypothesis"]["verdict"]["overall_verdict"], "SUPPORTED")
                integrity = self.api("/api/integrity", dataset)
                self.assertEqual((integrity["overall"], integrity["matched"], integrity["passed"], integrity["failed"]),
                                 ("PASS", files, validations, 0))
                trial_data = self.api("/api/trials", dataset)
                self.assertEqual(len(trial_data), trials)
                self.assertEqual(len(self.api("/api/logs", dataset)["records"]), checks)
                self.assertTrue(self.api("/api/checks/1", dataset))
                self.assertEqual(self.api("/api/metadata", dataset)["mode"], result["mode"])
        full = self.api("/api/overview", self.full)
        self.assertEqual((full["total_false_alarms"], full["detected_count"], full["already_down_count"], full["not_detected_count"]), (159,58,2,0))
        self.assertEqual(self.client.get("/api/overview").get_json()["dataset"], self.full)

    def test_condition_summary(self):
        for dataset in (self.full, self.pilot):
            conditions = self.api("/api/policy", dataset)["conditions"]
            self.assertEqual(len(conditions), 6)
            with (VERIFICATION_DIR / dataset / "condition_summary.csv").open(encoding="utf-8-sig", newline="") as f:
                expected = {(str(row["policy"]), int(row["loss_percent"])): row for row in csv.DictReader(f)}
            for actual in conditions:
                row = expected[(actual["policy"], actual["loss_percent"])]
                for metric in ("false_alarm_mean", "detection_mean_s", "http_failure_percent"):
                    self.assertAlmostEqual(actual[metric], float(row[metric]), places=4)
                self.assertEqual(actual["detection_valid_n"], int(row["detection_valid_n"]))

    def test_bad_requests(self):
        self.assertEqual(self.client.get("/api/overview?dataset=unknown").status_code, 400)
        self.assertEqual(self.client.get("/api/checks/999", query_string={"dataset":self.full}).status_code, 404)

if __name__ == "__main__":
    unittest.main(verbosity=2)
