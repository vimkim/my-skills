import importlib.util
import io
import json
from pathlib import Path
import subprocess
import unittest
from unittest import mock
from urllib.error import HTTPError

SCRIPT_PATH = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "my-repo-find"
    / "scripts"
    / "search_repos.py"
)

SPEC = importlib.util.spec_from_file_location("search_repos", SCRIPT_PATH)
assert SPEC and SPEC.loader
search_repos = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(search_repos)


class ParseAndFilterTests(unittest.TestCase):
    def test_parse_target_shorthand_and_urls(self):
        self.assertEqual(
            search_repos.parse_target("cli/cli"),
            ("github.com", "cli/cli", "https://github.com/cli/cli", "github"),
        )
        self.assertEqual(
            search_repos.parse_target("https://gitlab.com/cznic/sqlite.git/"),
            ("gitlab.com", "cznic/sqlite", "https://gitlab.com/cznic/sqlite", "gitlab"),
        )
        self.assertEqual(
            search_repos.parse_target("https://codeberg.org/forgejo/forgejo"),
            (
                "codeberg.org",
                "forgejo/forgejo",
                "https://codeberg.org/forgejo/forgejo",
                "codeberg",
            ),
        )
        self.assertEqual(
            search_repos.parse_target("github.com/owner/repo"),
            ("github.com", "owner/repo", "https://github.com/owner/repo", "github"),
        )
        with self.assertRaises(ValueError):
            search_repos.parse_target("not-a-valid-target")

    def test_normalization_and_gitlab_null_archived(self):
        gh_item = search_repos.normalize_github_item(
            {
                "fullName": "sqlite/sqlite",
                "url": "https://github.com/sqlite/sqlite",
                "description": "Mirror",
                "language": "C",
                "stargazersCount": 1000,
                "pushedAt": "2026-12-20T00:00:00Z",
                "license": {"key": "other", "name": "Other"},
                "isArchived": False,
            }
        )
        self.assertEqual(gh_item["forge"], "github")
        self.assertEqual(gh_item["license"], "other")
        self.assertFalse(gh_item["archived"])

        gl_item = search_repos.normalize_gitlab_item(
            {
                "path_with_namespace": "cznic/sqlite",
                "web_url": "https://gitlab.com/cznic/sqlite",
                "description": "Go port",
                "star_count": 515,
                "last_activity_at": "2026-12-21T11:25:41Z",
                "archived": None,
                "topics": ["cgo-free"],
            }
        )
        self.assertEqual(gl_item["forge"], "gitlab")
        self.assertFalse(gl_item["archived"])
        self.assertIsNone(gl_item["license"])
        self.assertEqual(gl_item["topics"], ["cgo-free"])

        cb_item = search_repos.normalize_codeberg_item(
            {
                "full_name": "foo/bar",
                "html_url": "https://codeberg.org/foo/bar",
                "description": "Example",
                "language": "Rust",
                "stars_count": 42,
                "updated_at": "2026-11-01T00:00:00Z",
                "archived": True,
            }
        )
        self.assertEqual(cb_item["forge"], "codeberg")
        self.assertTrue(cb_item["archived"])

    def test_dedup_and_filters(self):
        items = [
            {
                "forge": "github",
                "full_name": "a/one",
                "url": "https://github.com/a/one",
                "description": "Primary",
                "language": "Go",
                "stars": 500,
                "pushed_at": "2026-12-01T00:00:00Z",
                "license": "MIT",
                "archived": False,
                "topics": [],
            },
            {
                "forge": "github",
                "full_name": "a/one",
                "url": "https://github.com/A/One.git/",
                "description": "Duplicate",
                "language": "Go",
                "stars": 499,
                "pushed_at": "2026-12-01T00:00:00Z",
                "license": "MIT",
                "archived": False,
                "topics": [],
            },
            {
                "forge": "github",
                "full_name": "b/old",
                "url": "https://github.com/b/old",
                "description": "Old repo",
                "language": "Go",
                "stars": 900,
                "pushed_at": "2024-01-01T00:00:00Z",
                "license": "MIT",
                "archived": False,
                "topics": [],
            },
            {
                "forge": "github",
                "full_name": "c/arch",
                "url": "https://github.com/c/arch",
                "description": "Archived",
                "language": "Go",
                "stars": 1200,
                "pushed_at": "2026-12-10T00:00:00Z",
                "license": "MIT",
                "archived": True,
                "topics": [],
            },
            {
                "forge": "gitlab",
                "full_name": "d/small",
                "url": "https://gitlab.com/d/small",
                "description": "Too few stars",
                "language": None,
                "stars": 50,
                "pushed_at": "2026-12-10T00:00:00Z",
                "license": None,
                "archived": False,
                "topics": ["db"],
            },
        ]
        filtered = search_repos.apply_filters_and_sort(
            items,
            min_stars=100,
            pushed_after="2026-01-01",
            include_archived=False,
            sort="stars",
        )
        self.assertEqual([i["full_name"] for i in filtered], ["a/one"])

        with_archived = search_repos.apply_filters_and_sort(
            items,
            min_stars=100,
            pushed_after="2026-01-01",
            include_archived=True,
            sort="stars",
        )
        self.assertEqual([i["full_name"] for i in with_archived], ["c/arch", "a/one"])


class SearchAndInspectMockTests(unittest.TestCase):
    def test_search_codeberg_429_degrades_gracefully(self):
        gh_stdout = json.dumps(
            [
                {
                    "fullName": "sqlite/sqlite",
                    "url": "https://github.com/sqlite/sqlite",
                    "description": "Official mirror",
                    "language": "C",
                    "stargazersCount": 11000,
                    "pushedAt": "2026-12-21T00:00:00Z",
                    "license": {"key": "other"},
                    "isArchived": False,
                }
            ]
        )
        gl_payload = [
            {
                "path_with_namespace": "cznic/sqlite",
                "web_url": "https://gitlab.com/cznic/sqlite",
                "description": "CGo-free sqlite",
                "star_count": 515,
                "last_activity_at": "2026-12-21T11:00:00Z",
                "archived": None,
                "topics": ["cgo-free"],
            }
        ]

        def fake_http(url, headers=None, timeout=15.0):
            if "gitlab.com" in url:
                return gl_payload
            if "codeberg.org" in url:
                raise HTTPError(url, 429, "Too Many Requests", hdrs=None, fp=io.BytesIO())
            raise AssertionError(f"Unexpected URL: {url}")

        fake_proc = subprocess.CompletedProcess(
            args=["gh"], returncode=0, stdout=gh_stdout, stderr="Working...\n"
        )
        args = search_repos.build_parser().parse_args(
            ["search", "sqlite", "--format", "json"]
        )
        with (
            mock.patch.object(search_repos.shutil, "which", return_value="/usr/bin/gh"),
            mock.patch.object(search_repos.subprocess, "run", return_value=fake_proc),
            mock.patch.object(search_repos, "http_get_json", side_effect=fake_http),
        ):
            payload, code = search_repos.run_search(args)

        self.assertEqual(code, 0)
        self.assertEqual(
            [r["full_name"] for r in payload["results"]],
            ["sqlite/sqlite", "cznic/sqlite"],
        )
        self.assertTrue(any("429" in w and "codeberg" in w for w in payload["warnings"]))

        md = search_repos.format_search_markdown(payload)
        self.assertIn("sqlite/sqlite", md)
        self.assertIn("cznic/sqlite", md)
        self.assertIn("Warnings:", md)
        self.assertIn("HTTP 429", md)

    def test_inspect_merges_ecosystems_and_depsdev_and_handles_404(self):
        def fake_http(url, headers=None, timeout=15.0):
            if "ecosyste.ms" in url and "cli%2Fcli" in url:
                return {
                    "full_name": "cli/cli",
                    "description": "GitHub CLI",
                    "language": "Go",
                    "stargazers_count": 47623,
                    "pushed_at": "2026-12-18T16:53:42Z",
                    "license": None,
                    "archived": False,
                    "latest_release_tag": "v2.70.0",
                    "topics": ["cli", "git"],
                }
            if "deps.dev" in url and "cli%2Fcli" in url:
                return {
                    "openIssuesCount": 1178,
                    "starsCount": 47655,
                    "license": "MIT",
                    "scorecard": {"date": "2026-08-24T00:00:00Z", "overallScore": 6.8},
                }
            raise HTTPError(url, 404, "Not Found", hdrs=None, fp=io.BytesIO())

        args = search_repos.build_parser().parse_args(
            ["inspect", "cli/cli", "https://gitlab.com/missing/repo"]
        )
        with mock.patch.object(search_repos, "http_get_json", side_effect=fake_http):
            payload, code = search_repos.run_inspect(args)

        self.assertEqual(code, 0)
        self.assertEqual(len(payload["items"]), 2)
        cli = payload["items"][0]
        self.assertEqual(cli["license"], "MIT")  # Fallback from deps.dev
        self.assertEqual(cli["scorecard_score"], 6.8)
        self.assertEqual(cli["latest_release_tag"], "v2.70.0")
        self.assertTrue(any("404" in w for w in payload["warnings"]))

        md = search_repos.format_inspect_markdown(payload)
        self.assertIn("[cli/cli](https://github.com/cli/cli)", md)
        self.assertIn("6.8", md)
        self.assertIn("MIT", md)
        self.assertIn("Warnings:", md)


if __name__ == "__main__":
    unittest.main()
