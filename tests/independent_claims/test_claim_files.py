from scripts.check_claim_files import problems
from tests.anyone_can_recheck_a_report.git_support import GitCase
from tests.support import ROOT


def claim(identifier):
    return (f"## [{identifier}] I can see a fixture claim.\n"
            "Issue: https://github.com/chalkbadger/stay-safe/issues/791\n"
            f"Tests: [tests/{identifier}/](../tests/{identifier}/)\n\n"
            "- I see the fixture. `test_fixture.py::test_fixture`\n")


def claim_file(identifier):
    return "# Fixture claim\n\n" + claim(identifier)


class ClaimFileTests(GitCase):
    def test_two_new_claim_files_merge_in_either_order(self):
        repo = self.checkout()
        contracts = repo / "contracts"
        for name in ("first", "second"):
            self.git(repo, "checkout", "-q", "-b", name, "main")
            (contracts / f"fixture_{name}_claim.md").write_text(claim_file(f"fixture_{name}_claim"), encoding="utf-8")
            self.git(repo, "add", ".")
            self.git(repo, "commit", "-q", "-m", name)
        for first, second in (("first", "second"), ("second", "first")):
            with self.subTest(first=first):
                self.git(repo, "checkout", "-q", "-B", f"merged-{first}", "main")
                self.git(repo, "merge", "-q", "--no-edit", first)
                self.git(repo, "merge", "-q", "--no-edit", second)
                self.assertEqual(self.git(repo, "status", "--porcelain"), "")
                self.assertTrue((contracts / "fixture_first_claim.md").is_file())
                self.assertTrue((contracts / "fixture_second_claim.md").is_file())
                self.assertEqual(problems(contracts), [])

    def test_a_new_claim_in_the_shared_file_fails(self):
        contracts = self.root / "contracts"
        contracts.mkdir()
        shared = (ROOT / "contracts" / "claims.md").read_text(encoding="utf-8")
        (contracts / "claims.md").write_text(shared + "\n" + claim("fixture_new_claim"), encoding="utf-8")
        self.assertEqual(problems(contracts),
                         ["contracts/claims.md: put the new claim [fixture_new_claim] in contracts/fixture_new_claim.md"])

    def test_a_separate_file_needs_exactly_its_own_claim(self):
        contracts = self.root / "contracts"
        contracts.mkdir()
        (contracts / "two_claims.md").write_text(claim_file("two_claims") + "\n" + claim("another_claim"),
                                                 encoding="utf-8")
        (contracts / "no_claim.md").write_text("# Fixture claim\n", encoding="utf-8")
        (contracts / "wrong_name.md").write_text(claim_file("other_name"), encoding="utf-8")
        self.assertEqual(problems(contracts), [
            "contracts/no_claim.md: hold exactly one claim, [no_claim]; found none",
            "contracts/two_claims.md: hold exactly one claim, [two_claims]; found [two_claims], [another_claim]",
            "contracts/wrong_name.md: hold exactly one claim, [wrong_name]; found [other_name]",
        ])

    def test_this_repository_passes(self):
        self.assertEqual(problems(ROOT / "contracts"), [])
        self.assertTrue((ROOT / "contracts" / "independent_claims.md").is_file())

    def test_product_overview_points_to_separate_claims(self):
        overview = (ROOT / "docs" / "product.md").read_text(encoding="utf-8")
        self.assertIn("(../contracts/claims.md#contents)", overview)
        self.assertIn("(../contracts/)", overview)
