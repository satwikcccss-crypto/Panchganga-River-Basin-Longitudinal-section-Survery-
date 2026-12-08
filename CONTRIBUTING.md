# Contributing

Thank you for helping improve the Panchganga River Basin Atlas.

## Reporting a problem or a correction

Open an issue with one of the templates:

- **Data correction**: a wrong structure name, location, chainage or elevation. Please give the structure ID (for example `BR-07-03`), the correct value and your source (survey, government record, field visit, photograph).
- **Name verification**: a name for a structure marked `Unnamed … (manual review)`.
- **Bug report**: a script error or a figure problem.

## Proposing a change

1. Fork the repository and create a branch from `main`.
2. Keep the original inputs unchanged. Every correction must be traceable: record it in the configuration (`scripts/config.py`) with its source, not by editing output tables by hand.
3. Re-run the pipeline (see the README) and check that `docs/05_acceptance_criteria_checklist.csv` still passes.
4. Open a pull request using the template.

## Data policy

- Never invent names, elevations, coordinates or measurements. If something is unknown, mark it for manual review.
- Credit sources in the name register (`data/tables/T14b_structure_name_register.csv`).

By contributing you agree that your contribution is licensed under the repository's licences (MIT for code, CC BY 4.0 for documents and data), with credit to the original author, Satwik K Udupi.
