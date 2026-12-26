import contextlib
import io
import json
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from oss_doctor.cli import main


def response(data):
    return io.BytesIO(json.dumps(data).encode())


REPO = {"description": "Example", "topics": ["python"], "homepage": "https://example.org",
        "has_discussions": True}


class GitHubTests(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    @patch("oss_doctor.github.urlopen")
    def test_public_requests_and_unscored_report(self, fetch):
        fetch.side_effect = [response(REPO), response({"health_percentage": 80})]
        code, text, err = self.run_cli("--github", "example/.github")
        self.assertEqual((code, err), (0, ""))
        for phrase in ("Description present", "Topics present", "Homepage present", "Discussions enabled", "80%"):
            self.assertIn(phrase, text)
        self.assertNotIn("Score:", text)
        url = "https://api.github.com/repos/example/.github"
        self.assertEqual([call.args[0].full_url for call in fetch.call_args_list], [url, url + "/community/profile"])
        for call in fetch.call_args_list:
            self.assertFalse(call.args[0].has_header("Authorization"))
            self.assertGreater(call.kwargs["timeout"], 0)

    @patch("oss_doctor.github.urlopen")
    def test_suggestions_survive_unavailable_profile(self, fetch):
        fetch.side_effect = [response({"description": " ", "topics": [], "has_discussions": False}),
                             HTTPError("", 404, "absent", {}, None)]
        code, text, _ = self.run_cli("--github", "example/demo")
        self.assertEqual(code, 0)
        for phrase in ("Add a short description", "Add topics", "Consider linking", "Community profile unavailable"):
            self.assertIn(phrase, text)

    @patch("oss_doctor.github.urlopen")
    def test_errors(self, fetch):
        for problem, expected in [
            (HTTPError("", 429, "private detail", {}, None), "rate-limited"),
            (HTTPError("", 403, "private detail", {}, None), "denied"),
            (HTTPError("", 404, "private detail", {}, None), "not found"),
            (HTTPError("", 500, "private detail", {}, None), "HTTP 500"),
            (URLError("private detail"), "connection"),
            (io.BytesIO(b"not json"), "Invalid JSON"),
            (response([]), "JSON object"),
            (response({"topics": "broken"}), "Unexpected repository"),
        ]:
            with self.subTest(expected=expected):
                fetch.side_effect = [problem]
                code, text, err = self.run_cli("--github", "example/demo")
                self.assertEqual((code, text), (2, ""))
                self.assertIn(expected, err)
                self.assertNotIn("private detail", err)

    @patch("oss_doctor.github.urlopen")
    def test_local_paths_and_invalid_names_do_not_fetch(self, fetch):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(self.run_cli(folder), self.run_cli("check", folder))
        self.assertEqual(self.run_cli("github"), self.run_cli("check", "github"))
        for name in ("demo", "owner/..", "owner/repo/issues", "owner/repo?foo"):
            self.assertEqual(self.run_cli("--github", name)[0], 2)
        fetch.assert_not_called()
