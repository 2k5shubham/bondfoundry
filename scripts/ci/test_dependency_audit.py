import unittest
from unittest.mock import patch

from audit_dependencies import main, parse_allowlist, unapproved_npm_findings


class DependencyAuditTests(unittest.TestCase):
    def test_allowlist_requires_reason_and_review_date(self) -> None:
        with self.assertRaises(ValueError):
            parse_allowlist(
                {
                    "schema_version": 1,
                    "python": [{"id": "GHSA-example", "reason": "accepted"}],
                    "npm": [],
                }
            )

    def test_allowlisted_high_npm_advisory_is_accepted(self) -> None:
        report = {
            "metadata": {"vulnerabilities": {"high": 1, "critical": 0}},
            "vulnerabilities": {
                "example": {
                    "severity": "high",
                    "via": [{"source": 1234}],
                }
            },
        }
        self.assertEqual(unapproved_npm_findings(report, {"1234"}), [])

    def test_unapproved_transitive_npm_advisory_is_reported(self) -> None:
        report = {
            "metadata": {"vulnerabilities": {"high": 1, "critical": 0}},
            "vulnerabilities": {
                "parent": {"severity": "high", "via": ["child"]},
                "child": {"severity": "high", "via": [{"source": 5678}]},
            },
        }
        self.assertEqual(
            unapproved_npm_findings(report, set()),
            ["parent: unapproved advisories 5678", "child: unapproved advisories 5678"],
        )

    def test_unresolved_npm_advisory_fails_closed(self) -> None:
        report = {
            "metadata": {"vulnerabilities": {"high": 1, "critical": 0}},
            "vulnerabilities": {"example": {"severity": "high", "via": ["missing-package"]}},
        }
        self.assertEqual(
            unapproved_npm_findings(report, set()),
            ["example: could not resolve advisory IDs"],
        )

    @patch("audit_dependencies.run_npm_audit")
    @patch("audit_dependencies.run_python_audit", side_effect=RuntimeError("known findings"))
    @patch("audit_dependencies.ALLOWLIST_PATH")
    def test_npm_audit_still_runs_when_python_audit_fails(
        self, allowlist_path, _python_audit, npm_audit
    ) -> None:
        allowlist_path.read_text.return_value = '{"schema_version": 1, "python": [], "npm": []}'
        self.assertEqual(main(), 1)
        npm_audit.assert_called_once_with(set())


if __name__ == "__main__":
    unittest.main()
