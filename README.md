## Project temporarily suspended

Reason: identified methodological shortcomings, economic modelling errors, and insufficient empirical validation.

Previous quantitative conclusions require reassessment. The research framework is undergoing a staged redevelopment.



[README.md](https://github.com/user-attachments/files/35978020/README.md)

# Ownership-Based Distributism

*Economic doctrine, institutional architecture and research model*

Ownership-Based Distributism is a political-economic research project examining how broad access to productive ownership can increase individual economic autonomy and reduce dependence on employers, creditors and public institutions, while preserving private property, inheritance, entrepreneurship and market competition. Its objective is not equality of wealth, but access to genuine economic alternatives.

## Main documents

The main document contains 32 sections and two technical appendices, covering the philosophical foundations, proposed institutions, economic mechanisms, mathematical models, simulation results and limits of evidence.

| Language | Document |
| --- | --- |
| English (EN) | [Ownership-Based Distributism](Ownership_Based_Distributism_EN.md) |
| Nederlands (NL) | [Eigendomsgericht distributisme](Ownership_Based_Distributism_NL.md) |
| Русский (RU, original) | [Собственнический дистрибутизм](Собственнический_дистрибутизм.md) |

For the current computational methodology, sources and limitations, see Appendix A of the main document. Appendix B contains the numerical tables.

## Repository navigation

| Path | Contents |
| --- | --- |
| [research/distributism_calibration/](research/distributism_calibration/) | Current research package: synthetic wealth distributions, inheritance tax sensitivity, fiscal scenarios, policy simulations and ownership calculations. |
| [research/distributism_market/](research/distributism_market/) | Earlier market simulation with firms, banking, employment and financial markets. |
| [research/distributism_integrated/](research/distributism_integrated/) | Earlier integrated computational prototype and sensitivity analysis. |
| [research/distributism_audit/](research/distributism_audit/) | Earlier computational checks, historical tests and stress scenarios. |
| [research/distributism_model.py](research/distributism_model.py) | Initial simulation prototype. |
| [audits/](audits/) | Archived review and audit materials; not evidence of independent professional peer review. |

The earlier research packages are retained to document the development of the models. They do not represent the current policy specification. Some supporting documentation and audit materials remain in Russian.

## Current research package

| File | Purpose |
| --- | --- |
| [README.txt](research/distributism_calibration/README.txt) | Detailed methodology, assumptions, sources and limitations (Russian). |
| [empirical.py](research/distributism_calibration/empirical.py) | Synthetic wealth distributions, inheritance tax sensitivity and fiscal calculations. |
| [policy_model.py](research/distributism_calibration/policy_model.py) | Economic simulation model. |
| [run_policy.py](research/distributism_calibration/run_policy.py) | Runs 144 policy simulations: nine regimes, two economic states and eight random seeds, over 30 years. |
| [ownership.py](research/distributism_calibration/ownership.py) | Standalone direct and indirect ownership calculation. |
| [policy_summary.csv](research/distributism_calibration/policy_summary.csv) | Summary of policy results relative to matched control scenarios. |
| [policy_runs.csv](research/distributism_calibration/policy_runs.csv) | Individual simulation results. |
| [estate_sensitivity.csv](research/distributism_calibration/estate_sensitivity.csv) | Inheritance tax sensitivity under alternative assumptions. |
| [wealth_groups.csv](research/distributism_calibration/wealth_groups.csv) / [wealth_tail.csv](research/distributism_calibration/wealth_tail.csv) | Synthetic wealth distributions and upper-tail assumptions. |
| [historical_fiscal.csv](research/distributism_calibration/historical_fiscal.csv) / [fiscal_overlay.csv](research/distributism_calibration/fiscal_overlay.csv) | Fiscal decomposition and illustrative budget scenarios. |
| [tests.txt](research/distributism_calibration/tests.txt) / [reproducibility.txt](research/distributism_calibration/reproducibility.txt) / [checksums.txt](research/distributism_calibration/checksums.txt) | Recorded automated tests, reproducibility checks and output hashes. |

## Running the current models

Requirements: Python 3.10+ and NumPy. From the repository root:

```bash
cd research/distributism_calibration
python -m pip install -r requirements.txt
python empirical.py
python ownership.py
python run_policy.py
python -m unittest -v test_policy test_calibration
```

The calculation scripts generate CSV outputs in the working directory. Running them may overwrite the included results. Preserve the original outputs if comparing regenerated results with the archived checksums.

## Research status and limitations

This project is a theoretical framework and experimental computational research programme, not an empirically validated national economic model or a forecast for Belgium.

- The empirical, fiscal and policy simulation blocks are separate; the synthetic wealth sample is not integrated into the main simulation.
- The models use synthetic agents and scenario assumptions, with incomplete sectoral balance sheets.
- Inheritance tax scenarios are not statements of existing Belgian law or forecasts of actual tax revenue.
- The ownership calculation is not integrated into the main policy simulation; corporate control is not fully modelled.
- Automated tests and reproducibility checks do not establish external validity or causal effects.
- Independent professional review, individual microdata and comprehensive historical validation are still missing.

Sources and detailed assumptions are documented in the main text and the relevant research packages. Methodological criticism, replication attempts and identification of errors are welcome.

## Archive integrity

The original distribution archives include `INDEX.txt` manifests containing file sizes and SHA-256 hashes. Each manifest applies to its own language-specific archive; it is not a manifest for a merged multilingual repository.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24932712.svg)](https://doi.org/10.5281/zenodo.24932712)
