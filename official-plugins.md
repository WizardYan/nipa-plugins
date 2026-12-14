# Official NIPA plugin packages

Release [v2.3.5](https://github.com/WizardYan/nipa-plugins/releases/tag/v2.3.5) contains eight packages using the public NIPA SDK boundary and requires **NIPA 3.0.15 or newer**. The catalog retains compatible packages for older installations.

- [CAT12 1.1.2](plugins/cat12.md)
- [fMRIPrep 1.0.6](plugins/fmriprep.md)
- [FreeSurfer 1.1.4](plugins/freesurfer.md)
- [LST-AI (CPU) 1.0.5](plugins/lst_ai.md)
- [MRtrix3 0.3.2](plugins/mrtrix3.md)
- [Thalamic Nuclei Segmentation 1.1.3](plugins/thalamic_nuclei.md)
- [TRACULA 1.1.4](plugins/tracula.md)
- [XCP-D 26.2.4](plugins/xcp_d.md)

- [brainageR 0.1.2](plugins/brainager.md) — [release](https://github.com/WizardYan/nipa-plugins/releases/tag/brainager-v0.1.2); NIPA 3.0.17+, readable output names and producer/model subtitles; real SIF/MRI acceptance pending.

- [pyment 0.1.1](plugins/pyment.md) — [release](https://github.com/WizardYan/nipa-plugins/releases/tag/pyment-v0.1.1); NIPA 3.0.17+, readable output names and producer/model subtitles; real SIF/MRI acceptance pending.

- [Merge tables 0.1.0](plugins/merge_tables/README.md) — [installable package](https://github.com/WizardYan/nipa-plugins/releases/tag/merge_tables-v0.1.0); NIPA 3.0.19+, selected CSV aggregation with source provenance; no runtime image or license.

## Merge tables 0.1.1 update

[Merge tables 0.1.1](plugins/merge_tables/README.md) runs locally on the NIPA server by default, including Slurm sites. Requires **NIPA 3.0.20+**. Select CSV Artifacts and choose **Use in Analysis**. No SIF or license is required. [Package and checksums](https://github.com/WizardYan/nipa-plugins/releases/tag/merge_tables-v0.1.1). Version 0.1.0 remains available for NIPA 3.0.19.

## MRIQC 0.1.1

[MRIQC](plugins/mriqc/README.md) produces participant-level quality metrics and visual reports for raw BIDS MRI scans. Requires NIPA 3.0.36+ and MRIQC 26.1.1. This patch fixes memory argument parsing. Existing MRIQC 26.1.1 SIFs can be reused. Full scan validation is pending. [Package and checksum](https://github.com/WizardYan/nipa-plugins/releases/tag/mriqc-v0.1.1).
