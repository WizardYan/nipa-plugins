# MRIQC 0.1.1 for NIPA 3

Version 0.1.1 fixes memory argument parsing in MRIQC 26.1.1. Existing SIFs can be reused.

Run participant-level [MRIQC 26.1.1](https://mriqc.readthedocs.io/en/stable/usage.html) on raw BIDS sessions. A reviewer interprets the supplied metrics and images. This plugin does not validate BIDS compliance, assign pass/fail labels, exclude data, or run group analysis.

## Setup and use

1. In the same environment and storage configuration as your NIPA service, run `nipa3 plugin install /path/to/mriqc-0.1.1.nipa-plugin.tar.gz`. Add `--replace` when upgrading.
2. In Plugin Store, open MRIQC. Build the SIF from the pinned nipreps/mriqc image or register a matching 26.1.1 SIF. Use Singularity or Apptainer. No FreeSurfer license is needed.
3. Attach a raw BIDS dataset. Select subjects or sessions in Data → By folder → BIDS dataset. In Analysis → Expert choose **MRI image quality assessment**. Review the targets and confirm. NIPA chooses the executor.
4. Inspect **MRIQC visual report** under report and **MRIQC image quality metrics** under qc. Keep the JSON metric definitions alongside the Parquet data.

Example: selecting sub-01/ses-01 with one T1w and two BOLD runs requests QC for all three scans bound by NIPA. Each scan normally has a visual HTML report, a one-row IQM Parquet file and a JSON sidecar. Outputs are grouped by subject, session and attempt under derivatives/mriqc. The filenames retain task, acquisition and run labels. NIPA records the original paths in the execution input manifest.

## Scope and resources

- At least one T1w, T2w, BOLD or DWI image is required at execution. Each individual input port is optional so single-modality sessions can run. Unsupported sessions can reach planning and will fail before launching MRIQC.
- Use conventional local BIDS files with dataset_description.json. DWI requires matching .bval and .bvec beside the image. External symlink targets, arbitrary standalone files and derivatives are unsupported. Start with single-echo acquisitions.
- No custom parameters. Defaults are 4 CPUs, 16 GB RAM, 4 hours and 32 GB scratch per target. Adjust for large scans. Scratch must accommodate copies of the selected images and working files outside the raw dataset.
- The staged input is mounted read-only. MRIQC receives --no-sub, --notrack and --no-datalad-get. This is not network isolation. Treat reports and sidecars as sensitive study data.
- The container is referenced separately under its upstream Apache-2.0 license. The plugin does not redistribute it.

## Verification status

Package and adapter integration tested against NIPA 3.0.36 with synthetic files and a simulated container executable. A real MRIQC run, numerical checks and visual report review remain pending. Verify a representative session before scaling up.
