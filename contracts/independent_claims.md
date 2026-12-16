# Separate stay-safe claims

## [independent_claims] I can add a claim in its own file without a merge conflict when another new claim merges first.
Issue: https://github.com/chalkbadger/stay-safe/issues/791
Tests: [tests/independent_claims/](../tests/independent_claims/)

- When two branches from the same base each add a claim in its own file, git merges them in either order without a conflict and both pass the claim file check. `test_claim_files.py::test_two_new_claim_files_merge_in_either_order`
- When a change adds a claim to `contracts/claims.md`, the check fails and names the file the claim belongs in. `test_claim_files.py::test_a_new_claim_in_the_shared_file_fails`
- When a separate claim file holds two claims, no claim, or a claim whose ID differs from its file name, the check fails and names the file. `test_claim_files.py::test_a_separate_file_needs_exactly_its_own_claim`
- This repository's contracts pass the check. `test_claim_files.py::test_this_repository_passes`
- I can reach the separate claim files from the claims link in the product overview. `test_claim_files.py::test_product_overview_points_to_separate_claims`
