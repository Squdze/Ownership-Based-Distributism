# Version and release policy

## Version numbers
Use MAJOR.MINOR.PATCH. Baseline GitHub tag: `v1.0.0`; archived Zenodo label: `v1`.
- PATCH: corrections to wording, translations, documentation, or reproducible bugs without a substantive change in the research framework. Report any changed numerical results explicitly.
- MINOR: additional experiments, data, mechanisms or research results that extend the framework.
- MAJOR: substantial changes to the doctrine, model architecture, definitions or results that break comparability.
Do not preassign future version numbers to unfinished experiments.

## Language synchronization
The Russian document is the reference text. For every substantive change, update English and Dutch from the same Russian revision. Keep section IDs, equations, numerical data, citations, caveats and tables aligned. Record the source commit and language review status in the changelog or release notes. Do not label translations current if they lag the reference. Translation-only corrections must be recorded. Never invent or silently alter facts in translation.

## Release checklist
1. Keep experimental work separate from the released baseline, on a branch or in a clearly named experimental directory.
2. Review changes and rights to distribute every newly added third-party item. Record source, version, license and access conditions.
3. Run relevant model tests and reproduce affected outputs; document commands, dependencies, random seeds and actual results. Report failed checks as well.
4. Update translations, README, changelog, citation metadata and version information together.
5. Regenerate archive manifests for each distribution, including relative paths, byte counts and SHA-256 hashes, excluding the manifest itself. Never reuse an archive-specific manifest for a merged tree.
6. Commit reviewed files to GitHub and create an annotated release tag `vX.Y.Z`; include scope, limitations, and test status in the notes.
7. For substantive archived updates, use Zenodo's New version workflow on the existing record. Upload the reviewed distribution, set the version and license scope, and publish. Preserve the old DOI; record the new version DOI and concept DOI if available.
8. Update the GitHub README and CITATION.cff to reference the appropriate new DOI. The original v1 DOI remains valid. If necessary, create a metadata-only follow-up commit and document it.
9. Verify all links and compare the tagged contents and archived files. Do not claim exact correspondence unless checked.

## Evidence labels
Distinguish theoretical propositions, scenario assumptions, empirical observations, calibration targets, internal tests and independent validation. Publication and a DOI do not imply peer review.

## Responsibilities
The author approves releases, licenses, and public uploads. AI-assisted research and translation require author review. External expert review must be identified separately.
