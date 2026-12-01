import io
from pathlib import Path
import unittest
from zipfile import ZipFile

from check_zip import check

PREFIX = "rcm-agents-0.1.0-rc.4/"
REPO = Path(__file__).resolve().parents[2]


def sample(extra=None):
    stream = io.BytesIO()
    with ZipFile(stream, "w") as z:
        for path in ["package.json", "package-lock.json", "LICENSE"]:
            z.writestr(PREFIX + path, (REPO / path).read_bytes())
        if extra:
            z.writestr(PREFIX + extra[0], extra[1])
    stream.seek(0)
    return stream


class ReleaseGateTests(unittest.TestCase):
    def test_reviewed_template(self):
        check(sample((".env.example", (REPO / ".env.example").read_bytes())))

    def test_secret_in_approved_source(self):
        # Generated synthetic token, never an issued credential.
        token = "ghp_" + "aB3dE6" * 6
        with self.assertRaisesRegex(ValueError, "secret detected"):
            check(sample(("README.md", "github_token=" + token)))

    def test_scanner_detects_slack_token(self):
        token = "xoxb-" + "123456789012-987654321098-" + "Bk7qW9u2Lo4eM6s3Da8zC1Vp"
        with self.assertRaisesRegex(ValueError, "secret detected"):
            check(sample(("README.md", "slack_token=" + token)))

    def test_anthropic_token(self):
        token = "sk-ant-" + "api03-" + "synthetic" * 8
        with self.assertRaisesRegex(ValueError, "secret detected"):
            check(sample(("README.md", token)))

    def test_forbidden_files(self):
        for name in [".env", "src/.env.local", ".env.backup",
                     "server/denials_appeals/case_log/example.jsonl",
                     "server/denials_appeals/knowledge_base/sample.md",
                     "server/shared/memory/entries/example.json", "server/shared/memory/USER.md",
                     "server/telemetry/events/day.jsonl", "exports/appeal.pdf"]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                check(sample((name, "synthetic")))

    def test_reviewed_data_replaced(self):
        for name in [".env.example", "server/denials_appeals/case_log/.gitkeep",
                     "server/medical_biller/fixtures/denials.json"]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "content changed"):
                check(sample((name, "synthetic unreviewed data")))


if __name__ == "__main__":
    unittest.main()
