# Migration Proof (prototype v0.1.0)

An offline comparison utility for software migration teams, integration engineers and rule-engine developers. It compares two supplied output snapshots against an explicit case contract, not just row counts or coincidentally empty output. It deliberately refuses to mark missing evidence as success.

## Quick start
Python 3.10+; no network service or third-party library.
```sh
python proof.py examples/contract.json examples/reference.json examples/target.json --output demo-report.json
python -m unittest discover -s tests -v
```
The illustrative run deliberately exits 1: 2 matched, 1 mismatch, 3 not comparable. A fully matched run exits 0; malformed input or file error exits 2. The files and identifiers are entirely fictional.

## Case contract and observations
Contract: list of cases with unique case_id, input_id, baseline_id, key_fields, compare_fields, and optional expect_empty (true only for explicit negative/no-output controls).
Each reference and target file maps case_id to an object with input_id, baseline_id, revision, run_id, status='observed', rows (list of records).
Each pair must identify the same specified input and starting state; revision and run IDs are recorded separately. Rows must have each required field and unique nonnull scalar keys. Compare typed JSON values strictly; missing/extra keys and differing values are reported. Duplicate output keys or missing evidence make a case not comparable. Both sides empty cannot count as success absent a no-output contract. Equal outputs do not prove correctness of the reference itself.

Example generic use cases:
- A batch process calculated a different output quantity.
- A rule must generate an output when a predicate is true and none when it is false.
- A target snapshot is missing, from a different initial state or has duplicate record keys.
- A compare field is absent or has a different representation.

## Evidence and limitations
The report records hashes of input files, case and comparable denominators, result class and mismatch key/field without copying mismatched field values. File comparison is not execution, runtime proof, source analysis, authentication, or production acceptance. IDs are assertions supplied by the operator; use captured run metadata and independently verified starting state on real projects. Compare explicitly chosen fields only. No tolerance or business-rule evaluation yet. Never put production data, identifiers, private code or reports in public examples. Report keys may themselves be sensitive; keep generated reports local.

## Roadmap
Stable typed adapters, explicit comparison policies, upstream step snapshots, and a documented run-provenance format. Existing files are not overwritten. Contributions welcome once released.
