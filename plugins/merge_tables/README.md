# Merge tables 0.3.2

Combine selected CSV Artifacts into one CSV. No parameters, SIF or license are
required. Uses the execution backend configured in NIPA Administration → Compute.
Local sites run the merge on the NIPA server; Slurm sites submit it to Slurm.
The plugin does not override the site executor. On Slurm, selected CSVs and the
output directory must be accessible from the compute node, and Python 3 must
be available in the job environment.
Requires NIPA 3.0.20 or newer.

Version 0.3.1 removes the local-only executor override from 0.3.0. Refresh and
review the workflow after updating; existing runs and outputs are unchanged.

Version 0.3.2 accepts both imported CSV resources (`primary`) and generated CSV
resources (`output`), including outputs from brainageR, pyment and Merge tables.
Each selected Artifact must contain exactly one CSV among these resource roles.
Non-CSV auxiliary resources are ignored; multiple candidate CSVs cause an error
identifying the Artifact instead of silently selecting a file.

## Use

1. In Data, select the CSV Artifacts to combine and click **Use in Analysis**.
2. Choose **Merge selected CSV tables** in Expert.
3. Confirm and run, then open or download **Merged table** in Data.

After upgrading from 0.2.0 or earlier, refresh the workflow to remove obsolete
merge policy parameters before review and execution.

## Result

```csv
subject,session,predicted_age,score
sub-001,ses-01,54.2,
sub-002,ses-01,,0.92
```

The first two columns are always `subject` and `session`. Missing or blank
identity values are filled from Artifact metadata. Nonempty CSV identities are
preserved; conflicting metadata causes a clear error. Equivalent BIDS prefixes
are accepted (for example `001` and `sub-001`).

All original variable columns are retained. Different columns are combined
automatically, with empty cells for missing values. Values stay text, preserving
precision and leading zeros. All data rows are appended, including repeated
subject/session rows. This is not a horizontal join by key.

No file paths, execution IDs or provenance columns are added to the CSV. The six
legacy Merge tables `nipa_source_*` columns are removed when combining an older
merged result. Other original variables remain unchanged.

## Provenance and validation

Only **Merged table** is registered as an output Artifact. NIPA input bindings
retain links to every selected source Artifact and its producing run. An internal
`merge_provenance.json` audit file records source metadata, checksums and output
row ranges separately; it is not a second selectable output.

The plugin uses only Python's standard library and the portable input manifest.
It imports no NIPA code and reads no NIPA database. It processes exactly the
selected CSV Artifacts and never discovers additional files or upstream results.

Inputs must be UTF-8 (including UTF-8 BOM) CSVs with a unique, nonempty header.
Quoted commas and newlines are supported. Malformed, empty, changing or missing
inputs fail without publishing a partial result. Each attempt writes a separate
folder and never overwrites previous runs or original files.
