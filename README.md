# Reason Handoff Acceptance Receipt

An independent, offline portfolio prototype inspired by [Reason's long-running cloud agents](https://www.ycombinator.com/companies/reason). A "tests passed" summary can arrive after a teammate exports a different version. The recipient should be able to see whether each required check actually refers to the delivered artifact and revision.

The company already provides team sessions and migration/handoff tooling. This prototype explores one narrow question about the evidence accompanying an artifact; it does not assert that the live product omits this behavior. It neither connects to Reason nor runs any code from a manifest.

## Run

Requires Python 3.9+ and no dependencies.

```sh
python handoff_receipt.py fixture.json
python -B -m unittest -v test_feature.py
```

The synthetic museum-hours CSV scenario produces one READY handoff and three HOLDs: a check for an earlier revision, conflicting reports for the current revision, and a check for a different CSV. The demo exits 1 intentionally. Exit 0 means all required checks passed for all handed-off artifacts; exit 2 means invalid input.

Give each handoff an ID, an artifact identifier, a revision identifier, a nonempty list of required check names, and an array of proof records. Each proof declares its artifact, revision, check, and pass/fail result; inspect `fixture.json` for an example. Names must match exactly. Conflicting pass/fail reports for the same artifact and revision are held rather than guessed. Identical reports don't change the verdict. Evidence for another artifact cannot satisfy a missing check.

This is a manifest consistency check, not proof that a test ran. For use in a real system, a trusted CI producer would need to bind the revision identifier to the actual artifact and provide attestations. No agents, services, or live repositories are used in the demo.
