import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import requests
from typer.testing import CliRunner

from main import app
from safescore.engine import SafeScoreEngine
from safescore.storage import CacheManager


class ScanTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cache = CacheManager(str(Path(tmp.name) / "cache.db"))
        self.start_patch(patch("safescore.engine.CacheManager", return_value=cache))
        self.start_patch(patch.dict(os.environ, {}, clear=True))
        self.post = self.start_patch(patch("requests.post"))
        self.get = self.start_patch(patch("requests.get"))

    def start_patch(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def scan(self, *args, code=0):
        result = CliRunner().invoke(app, ["example.com", *args])
        self.assertEqual(result.exit_code, code, result.exception)
        return json.loads(result.stdout)

    def test_no_data_is_unscored_and_retried(self):
        result = self.scan(code=1)
        self.assertIsNone(result["composite_score"])
        self.assertIsNone(result["composite_category"])
        self.post.assert_not_called()
        os.environ["URLHAUS_API_KEY"] = "test"
        self.post.return_value.json.return_value = {"query_status": "no_results"}
        self.assertEqual(self.scan()["composite_score"], 100)
        self.assertEqual(self.post.call_args.kwargs["data"]["url"], "https://example.com")

    def test_cache_refresh_and_veto(self):
        os.environ.update(GOOGLE_SAFE_BROWSING_API_KEY="test", MXTOOLBOX_API_KEY="test")
        self.post.return_value.json.return_value = {}
        self.get.return_value.json.return_value = {"Failed": []}
        fresh = self.scan("--pretty")
        self.assertEqual(fresh["composite_score"], 100)
        self.assertNotIn("ml_analysis", fresh)
        self.post.return_value.json.return_value = {"matches": [{}]}
        self.assertEqual(self.scan(), fresh)
        self.post.assert_called_once()
        self.assertEqual(self.scan("--no-cache")["composite_score"], 10)
        self.assertEqual(self.scan()["composite_score"], 10)

    def test_errors_do_not_score_or_leak_keys(self):
        os.environ.update(GOOGLE_SAFE_BROWSING_API_KEY="secret", URLHAUS_API_KEY="test",
                          APIVOID_API_KEY="test", MXTOOLBOX_API_KEY="test")
        self.post.side_effect = [
            requests.Timeout("url?key=secret"),
            Mock(json=lambda: {"query_status": "invalid_url"}),
            Mock(json=lambda: {"success": True}),
        ]
        self.get.return_value.json.return_value = {"Failed": [{}, {}]}
        report = self.scan()
        self.assertEqual(report["composite_score"], 80)
        self.assertNotIn("secret", json.dumps(report))
        for provider in report["providers"][:3]:
            self.assertEqual(provider["status"], "error")
        for call in self.post.call_args_list + self.get.call_args_list:
            self.assertGreater(call.kwargs["timeout"], 0)

    def test_veto_never_raises_score(self):
        os.environ["URLHAUS_API_KEY"] = "test"
        self.post.return_value.json.return_value = {"query_status": "ok", "url_status": "online"}
        self.assertEqual(self.scan()["composite_score"], 0)

    def test_ml_once_per_request_including_cache(self):
        os.environ["APIVOID_API_KEY"] = "test"
        self.post.return_value.json.return_value = {"risk_score": {"result": 10}}
        engine = SafeScoreEngine()
        engine.ml_manager = Mock()
        engine.ml_manager.analyze.return_value = {"test": True}
        with patch("main.SafeScoreEngine", return_value=engine):
            for count in (1, 2):
                self.assertTrue(self.scan("--ml-analyze")["ml_analysis"]["test"])
                self.assertEqual(engine.ml_manager.analyze.call_count, count)
            self.assertNotIn("ml_analysis", self.scan())
        self.post.assert_called_once()

    def test_bundled_model_json(self):
        os.environ["APIVOID_API_KEY"] = "test"
        self.post.return_value.json.return_value = {"risk_score": {"result": 10}}
        result = self.scan("--pretty", "--ml-analyze")
        self.assertEqual(result["composite_category"], "SAFE")
        ml = result["ml_analysis"]
        self.assertEqual(ml["ml_features"], [50, 50, 90, 50, 50, 90])
        self.assertTrue(0 <= ml["torch_output"][0][0] <= 1)
