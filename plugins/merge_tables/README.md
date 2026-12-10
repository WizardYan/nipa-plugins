# Merge tables 0.2.0

Append explicitly selected CSV Artifacts across subjects and sessions into one
dataset-level CSV. This plugin uses Python's standard library; no SIF, scientific
runtime, license, NIPA imports or direct database access is needed.

## Use in NIPA

Requires **NIPA 3.0.20 or newer**, supporting plugin-defined execution policy
and the unified **Use in Analysis** action. Version 0.1.0 remains available
for NIPA 3.0.19 with its original site-executor policy.

1. In Plugin Store, choose **Check for updates**, then install or update Merge tables.
2. In Data → By Artifact type, check the CSV Artifacts to merge. Review selection
   includes selected files outside the current filters; clear any unwanted files.
3. Choose **Use in Analysis**. With multiple Artifacts selected this creates one
   explicit Artifact-set target containing exactly the selected IDs (up to 500).
4. In Expert, choose **Merge selected CSV tables** to set the workflow goal,
   configure the policies, then confirm and run. A session-level target is intentionally
   refused: this operation requires the explicit set of files.
5. In Data, find **Merged table** and **Table merge provenance** produced by
   `merge_tables`, or filter by the merge execution/workflow run.

## Inputs, parameters and outputs

Input `tables` accepts registered `table` subtypes with exactly one primary
local `.csv` resource each. It never discovers extra files, joins rows by key,
averages results, infers subject/session from filenames or runs upstream tools.
UTF-8 and UTF-8 BOM inputs, quoted commas/newlines, reordered columns and
multiple rows per file are supported. Values remain text without numeric
conversion, preserving leading zeros and numeric precision.

- **Column matching** defaults to matching data-column-name sets; optional
  `subject` and `session` columns do not affect schema matching. Choose **Keep all
  columns** for a union schema with blank cells where a source has no column.
- **Multiple tables for one subject/session** defaults to stopping. Select the
  intended run or choose **Keep all** explicitly. Multiple rows in one source
  are always retained; duplicate rows are never silently removed.

`merged.csv` contains `subject`, `session`, the original data columns, and:

| Column | Meaning |
|---|---|
| `nipa_source_artifact_id` | Exact source Artifact |
| `nipa_source_execution_id` | Source execution, if recorded |
| `nipa_source_workflow_run_id` | Source workflow run, if recorded |
| `nipa_source_producer` | Producing transformation, if recorded |
| `nipa_source_file` | Resolved original CSV path |
| `nipa_source_row` | One-based nonempty data-row ordinal within that file |

Subject/session come from Artifact entities when the CSV field is absent or
blank. Existing nonempty values are preserved and must agree where the metadata
supplies a value; `001` and `sub-001` (or `01` and `ses-01`) are equivalent
identities. Unknown subjects do not establish a duplicate sample. Missing provenance remains
blank, never invented. Existing reserved `nipa_source_*` column names are
rejected so a second merge cannot overwrite source lineage.

`merge_provenance.json` records the merge execution/attempt/run, policies, exact
source metadata, source SHA-256 hashes, output row ranges and the merged CSV's
checksum. NIPA's execution bindings provide source-to-merge lineage; the output
Artifacts receive the merge execution and run association through the generic
output-registration path. Raw inputs and historical records are not rewritten.

Inputs are copied to temporary snapshots and checked against their original
hashes before parsing. The hashes in the provenance file describe exactly the
bytes used for merging. Original file identities are checked again before
publication; snapshots are removed on success or failure.

Each attempt publishes a separate result folder under
`derivatives/merge_tables/.../collections/<execution>/<attempt>/`. A failure
publishes no partial CSV. Missing, malformed, empty, unsupported or changing
inputs fail clearly rather than yielding a misleading successful partial merge.

Example: select two pyment prediction Artifacts for `sub-001/ses-01` and
`sub-002/ses-01`, then run the default policies. The result contains both rows,
their subject/session labels and separate source Artifact/execution IDs.

## Validation status

This candidate passes 23 plugin engineering tests, including actual local NIPA
executions on local, Slurm-configured and unconfigured sites, output registration,
lineage queries, strict isolation, reproducible packaging and clean installation.
Regression cases cover optional/blank identities, BIDS prefixes, unknown sample
identity, differing schemas, changing inputs, and deterministic merging of 25
selected tables. Tests use synthetic CSVs and do not modify historical records.
This candidate has not been deployed or verified in the GUI.

The manifest declares `implementation.executor: local`. Merge execution runs
on the machine hosting the NIPA server, even when the site's scientific
executor is Slurm; no `sbatch` submission or site-wide executor change is needed.
Activity, cancellation, output registration and provenance use the normal NIPA
execution records. Local unavailability is reported, with no silent Slurm
fallback. No runtime image or license setup is required.
