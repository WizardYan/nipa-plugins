# pyment

Plugin **0.1.1** · Runtime **5.1.0** · Requires **NIPA 3.0.17 or newer**

Predict brain age from one raw T1w MRI per selected target.

[README, input requirements and runtime setup](pyment/README.md) · [Download package](https://github.com/WizardYan/nipa-plugins/releases/download/pyment-v0.1.1/pyment-0.1.1.nipa-plugin.tar.gz)

SHA-256 `e64d8770930d805bd297e6d3a991f95e1c6094581567e169f06c820b7bae0205`

## Readable outputs

**Brain age prediction** and **Model input image** use **pyment · multi-2025** or **pyment · reg-2025** subtitles, following the selected Prediction model.
These names appear through NIPA's generic presentation support in Guided, Expert, workflow output nodes and step output panels. Technical Artifact types remain visible as secondary detail. Output names and models are searchable.

Types, compatibility attributes, filenames, scientific commands and historical Artifact records are unchanged. Presentation metadata belongs to this package's `plugin.yaml`; no plugin-specific frontend branch is required.

## Runtime setup and verification limits

Use **Build SIF with Singularity** (**Install runtime** with Apptainer), or register an existing compatible SIF. The package contains no runtime image, model weights or license. A FreeSurfer license is required for FastSurfer preprocessing.

Strict isolation checks, reproducible archives and clean installation passed. The 46 combined plugin engineering tests exercise simulated containers and runtime-install workers. The display was verified in an isolated GUI. **Full real SIF builds and real MRI predictions remain unverified.**

[plugin.yaml](pyment/plugin.yaml) · [run.py](pyment/run.py) · [All official plugins](../official-plugins.md)
