# What the release checks cover

The package job uses a sparse checkout and explicit unittest targets in
[the workflow](../.github/workflows/publish.yml). It exercises the installed
interfaces on fabricated cases, numerical rules, selected study utilities,
version metadata and published engineering demo verification. It checks
the CPU JAX replay against the frozen implementations. It still requires
strict distribution checks and verification of the four signed demos from
the wheel. Population verification recomputes the registered tasks.
The separate platform smoke job builds from source and runs only the
generated teaching flow. No study data directory is required for that job.

## Outside this package gate

Do not interpret a passing build as a full repository test or study result.
Study owners must run separately authorized checks with their own inputs.

- Exclude the assess, blindrun, blindrun_remit, fix_remit, interval, keep_table,
  pipe_re4000, remit, interaction_v09_package and watch modules. These use
  study contracts, prior rounds, reference tables or historical artifacts.
- Exclude cases, domain, search, splits, variants, racecar_learning_curve
  and racecar_script. These involve split inventories, case sources, study
  code or prior records. Mixed modules also contain standalone checks.
- Exclude drivaerml_domain_check_analysis, drivaerml_remit_v05 and
  tacr_compare because of split, study-root or saved-result dependencies.
  In drivaerml_domain_check only run fabricated math and local cache tests.
- In baselines omit shared-split and domain-file tests. In methods retain
  the pre-fit rejection and two fabricated matched-control checks.
  In score exclude the through-split integration. These checks otherwise
  involve case generation or held-back IDs even where answers are simulated.
- In population omit the fresh-run tamper exercise. In validation omit
  retraining and the live runner contamination exercise. Keep signed
  verification and receipt mutation checks.

Adding a fixture or new test requires reviewing its reads, subprocesses
and imports, then updating both the file list and test targets.
