# Research integrity and archive inventory

Status: documentation correction, 2026-12-08. No replacement economic model is approved. The research freeze remains in force. This document does not modify the research protocol or claim empirical validation.

## T03 — source integrity

The archived [patch_model.py](archive/research/distributism_calibration/patch_model.py) reads policy_model.py, uses literal string replacements and writes the result back to that same file. It does not check the expected number of replacements or verify the source digest. It is an historical development artifact, not an approved build or reproduction step. The archived [README.txt](archive/research/distributism_calibration/README.txt) specifies empirical.py, ownership.py, run_policy.py and the unit tests, not patch_model.py.

Do not run historical scripts in the original repository checkout. For historical replication, use a disposable copy of the specific package outside the archive. Review commands before execution. Preserve inputs and outputs separately. Never silently replace a failed result.

For future research code, the acceptance conditions are:
- Source changes are normal reviewed Git diffs, committed before experiments. No runtime rewriting of model source by string substitution. Configuration is explicit, separately versioned and recorded.
- Record the exact source commit, dependency versions, input hashes, configuration, seed manifest, commands, measurement definitions and output hashes for each experiment.
- Keep generated outputs in a fresh run directory. Refuse accidental reuse of the directory. Record failures rather than overwriting them.
- Check source and immutable input digests before and after each run; a mismatch invalidates the run. Review working-tree changes and untracked files as well.
- Use isolated historical copies for replication. Do not copy archived results into the active model's output directory or use historical tests as evidence of empirical validity.
- Distinguish technical tests, empirical baseline validation and causal claims.

The archived script remains untouched. There is no active replacement model to test against these conditions yet. T03 is contained in the archive; final acceptance is pending an actual new implementation and execution.

## T04 — verified archive mapping

Compared the original snapshot [104307d](https://github.com/Squdze/Ownership-Based-Distributism/commit/104307dbc5e57a5341e05acb20795abf4679ae37) with working commit [907693b](https://github.com/Squdze/Ownership-Based-Distributism/commit/907693bd0a2edee859ca5d601c3f1c0371252455) using complete Git trees (not truncated). All 68 original files under research/ and audits/ have exactly one matching path under archive/; all 68 archived files match by Git blob SHA-1 and byte count. Total: 1316892 bytes. No extra files in those two archived directories. The current tree contains no root-level research/ or audits/ files.

The following 5 groups of files share identical Git blob hashes. They are retained intentionally because historical packages are independently reproducible; they are not five independent pieces of evidence.

- `f9534fc1b76ae45c55d0f4e53ab676893ef57960`: `archive/research/distributism_audit/distributism_scenarios.csv`; `archive/research/distributism_scenarios.csv`
- `4fa58728edbe1dbdd315e371c02fcee2a8749321`: `archive/research/distributism_audit/original.py`; `archive/research/distributism_model.py`
- `9641faf741718f04836121c8e28b53aa26cad81c`: `archive/research/distributism_calibration/policy_log.txt`; `archive/research/distributism_calibration/policy_log_repeat.txt`
- `24ce15ab7ead32f98c7ac3edcd34bb2010ff4326`: `archive/research/distributism_calibration/requirements.txt`; `archive/research/distributism_market/requirements.txt`
- `fd56fa12f4861e6b965c43e82bb975386efff74d`: `archive/research/distributism_integrated/integrated.py`; `archive/research/distributism_market/legacy.py`

The five historical audit files have distinct Git blob hashes. This does not establish semantic independence. The inventory is a record of Git object identity, not a new SHA-256 verification or a Zenodo verification.

The original INDEX.txt is a historical distribution manifest, not an active model pointer. Its paths are relative to the original distribution. The v1.0.0 release and Zenodo v1 are not modified by this documentation change.

## Verified inventory

| Archive path | Bytes | Git blob SHA-1 |
| --- | ---: | --- |
| `archive/audits/Вставленный Markdown(1).md` | 54523 | `7884cc97f6d5488e32bf3a0732e993c0c69189e3` |
| `archive/audits/Вставленный Markdown(2).md` | 54965 | `646ff19e74758626ee6971910cf7d460ed8551a2` |
| `archive/audits/Вставленный текст(2).txt` | 21252 | `82c459b0d9af5dd064ac267781e8f13ee7df3d29` |
| `archive/audits/Вставленный текст(20261206-211048).txt` | 36071 | `cc682fd6b533a1a57be2df8ff0a0b57cd9174324` |
| `archive/audits/Вставленный текст(8).txt` | 41931 | `3b163ff0fc318c2584a1f51a20d7ed93d772f9e3` |
| `archive/research/distributism_audit/README.txt` | 2679 | `d704680eafb40ab79f51b9b1aebb438e59d218fb` |
| `archive/research/distributism_audit/bank_stress.csv` | 453 | `e703247a8cc27e0466fc691f97c9ca68c5d160f7` |
| `archive/research/distributism_audit/cohort_results.csv` | 34988 | `febb80cea8fbfdcec339ec6ee4844e089eb93c19` |
| `archive/research/distributism_audit/distributism_scenarios.csv` | 50515 | `f9534fc1b76ae45c55d0f4e53ab676893ef57960` |
| `archive/research/distributism_audit/extended_model.py` | 9488 | `4e74bca2104e43efea649028b7972f25696f3c6d` |
| `archive/research/distributism_audit/extended_run.txt` | 4197 | `9d1cae4c9d3f7e0a5db08deeeac58de0ce82c44c` |
| `archive/research/distributism_audit/hashes.txt` | 341 | `6f0e96df343ccd725267378ae30b96eb72ad10ac` |
| `archive/research/distributism_audit/historical_test.csv` | 1685 | `e8ae0adfec6620fa79ff8c35a7e157f5674162cc` |
| `archive/research/distributism_audit/macro_sensitivity.csv` | 21166 | `e86570176489a6d976a1a9a8e76d5f329c1bcc66` |
| `archive/research/distributism_audit/original.py` | 5791 | `4fa58728edbe1dbdd315e371c02fcee2a8749321` |
| `archive/research/distributism_audit/original_run.txt` | 1904 | `f0b52c43d8ac734defb2588151eb70a0d045567d` |
| `archive/research/distributism_calibration/README.txt` | 7709 | `63f198eda5becc0815481c7960cf35a101935017` |
| `archive/research/distributism_calibration/checksums.txt` | 167 | `30fbe8c47516474756e2f9bc009844dabd42f2f8` |
| `archive/research/distributism_calibration/empirical.py` | 4229 | `2db9d799ebee9ebc10e1d6ac31e568e3b5838387` |
| `archive/research/distributism_calibration/estate_sensitivity.csv` | 3782 | `c26c390051e1b72e36e3cde9ea69bcd30e7c728c` |
| `archive/research/distributism_calibration/fiscal_overlay.csv` | 1719 | `c6835f852c42d3e52894f9abfd1c8ef41d1d23f8` |
| `archive/research/distributism_calibration/historical_fiscal.csv` | 303 | `2ea356a1ee50f65545b50fc2c2e90d71c0ad7e84` |
| `archive/research/distributism_calibration/ownership.py` | 1362 | `34bd5bb8c66ac697ff4ef49d214d45bd63fb3d68` |
| `archive/research/distributism_calibration/ownership_example.csv` | 159 | `60b9444e2bbd7fed992124532f88d92058db7182` |
| `archive/research/distributism_calibration/patch_model.py` | 3944 | `c195bd1a9967d320341b08d0311d41f7f89c7306` |
| `archive/research/distributism_calibration/policy_log.txt` | 629 | `9641faf741718f04836121c8e28b53aa26cad81c` |
| `archive/research/distributism_calibration/policy_log_repeat.txt` | 629 | `9641faf741718f04836121c8e28b53aa26cad81c` |
| `archive/research/distributism_calibration/policy_model.py` | 37262 | `01dabf0187070c00886d89d0a2e478c02662a91d` |
| `archive/research/distributism_calibration/policy_runs.csv` | 35413 | `3b611c72b2d690906ea67af377bbf8211170c32c` |
| `archive/research/distributism_calibration/policy_summary.csv` | 14900 | `ecf1c15dcc8d8c1756c61db3ed10b6493c37025e` |
| `archive/research/distributism_calibration/reproducibility.txt` | 43 | `0c01bcb182a5f9e65b412b5b4fdf8ea78669a4d6` |
| `archive/research/distributism_calibration/requirements.txt` | 6 | `24ce15ab7ead32f98c7ac3edcd34bb2010ff4326` |
| `archive/research/distributism_calibration/run_policy.py` | 2529 | `eed0e10368ad581487c69f8e6ea5ee50a16a0309` |
| `archive/research/distributism_calibration/test_calibration.py` | 1971 | `430e07d6189a7e18234e90c649e2875385a0ea07` |
| `archive/research/distributism_calibration/test_policy.py` | 5178 | `cd567f9b720c55a7308c97b56242a1e3c1be5793` |
| `archive/research/distributism_calibration/tests.txt` | 2001 | `7f7ce970607ede8bff9d7a8eca02c2b02b6a999f` |
| `archive/research/distributism_calibration/wealth_groups.csv` | 880 | `576b5428c453922df92ad8018869e6277c5da40b` |
| `archive/research/distributism_calibration/wealth_tail.csv` | 436 | `d6bdd4e1587cd6fe894de46c200fa038b0504bec` |
| `archive/research/distributism_integrated/README.txt` | 8224 | `8668fbe3efa9a147df36a8fe71745a7a01987af5` |
| `archive/research/distributism_integrated/checksum.txt` | 78 | `f5d101fd62e7d015fb4a7753bf2cb12a56a536f1` |
| `archive/research/distributism_integrated/integrated.py` | 21697 | `fd56fa12f4861e6b965c43e82bb975386efff74d` |
| `archive/research/distributism_integrated/parameters.json` | 4455 | `97dc6101cd1c37949c9ef38b4632a2743209efa4` |
| `archive/research/distributism_integrated/reproducibility.txt` | 28 | `5854b12161400b5405bbd235e95dc6a9b08a04dd` |
| `archive/research/distributism_integrated/requirements.txt` | 13 | `d59d856f1cc6c05962ca6bd4f14dd3315acd207c` |
| `archive/research/distributism_integrated/results.csv` | 186222 | `5a7048d486bed2ae7d1953e7bb73fa19428aff72` |
| `archive/research/distributism_integrated/seed_sensitivity.csv` | 2593 | `d8e2a7d52436a7b73553b38974e4665c76a02c87` |
| `archive/research/distributism_integrated/sensitivity.py` | 1053 | `f276cc7ed1cb1660c642629f5c4518ba07ae8156` |
| `archive/research/distributism_integrated/test_integrated.py` | 2447 | `ce4e2e7f21eec87376d32e63cecc06db6a333be9` |
| `archive/research/distributism_integrated/tests.txt` | 775 | `7b033dc7ba67700df11a55a131e318e9e57f89fd` |
| `archive/research/distributism_market/README.txt` | 10104 | `44709e828aec9657fcade1fa01f3e241f074f743` |
| `archive/research/distributism_market/build.py` | 17372 | `f69f1304bf95cff0db6026eb275e9a14bbb18e32` |
| `archive/research/distributism_market/checksum.txt` | 78 | `837da9b1d95132aa367bb55d9a11722315945b8c` |
| `archive/research/distributism_market/diagnose.py` | 1340 | `e4704f88a7a6bf413833451b523cd39b9af1dd1f` |
| `archive/research/distributism_market/finish_patch.py` | 4301 | `599b1479c156e2171a48a8eb6dae9b76bd318c89` |
| `archive/research/distributism_market/legacy.py` | 21697 | `fd56fa12f4861e6b965c43e82bb975386efff74d` |
| `archive/research/distributism_market/legacy_decomposition_control.csv` | 307 | `0bf06038474772a736e39cd4e0b38166d3e90a88` |
| `archive/research/distributism_market/legacy_decomposition_reform.csv` | 308 | `284a02d4eeac7a831a69273ebfa7fde339d938b6` |
| `archive/research/distributism_market/market_model.py` | 35828 | `64d853e405e4e212e4c79e44bce1ce57dbc488cb` |
| `archive/research/distributism_market/parameters.json` | 12649 | `fc7bd0e6c2131935571afc85224f5467ad6584ce` |
| `archive/research/distributism_market/patch.py` | 6769 | `59068d29ab519a72f1e9ded05f34524cfd3b2ea7` |
| `archive/research/distributism_market/reproducibility.txt` | 24 | `d553e5541698a9df27f28115db64e4e1060e9360` |
| `archive/research/distributism_market/requirements.txt` | 6 | `24ce15ab7ead32f98c7ac3edcd34bb2010ff4326` |
| `archive/research/distributism_market/results.csv` | 445969 | `4c0fd2f7d64f6c63bbc1c8dca3ef32bd910c9a4a` |
| `archive/research/distributism_market/runlog.txt` | 2508 | `740cc716721b3588ae0efd02136945667b6a150a` |
| `archive/research/distributism_market/test_market.py` | 5178 | `9aacd87eeec664987d8e7516b9cb8b64ec5cf82c` |
| `archive/research/distributism_market/tests.txt` | 1363 | `bbc107c33009ca591ca022be1604dff47dacb716` |
| `archive/research/distributism_model.py` | 5791 | `4fa58728edbe1dbdd315e371c02fcee2a8749321` |
| `archive/research/distributism_scenarios.csv` | 50515 | `f9534fc1b76ae45c55d0f4e53ab676893ef57960` |
