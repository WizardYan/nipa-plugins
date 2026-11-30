# brainageR

Plugin **0.1.2** · Runtime **2.1** · Requires **NIPA 3.0.17 or newer**

Predict brain age from one raw T1w MRI per selected target.

[README, input requirements and runtime setup](brainager/README.md) · [Download package](https://github.com/WizardYan/nipa-plugins/releases/download/brainager-v0.1.2/brainager-0.1.2.nipa-plugin.tar.gz)

SHA-256 `86eb206e53a51b925c25e81e3b76aff2cd1bc409bfb6c4c04d97cb36bfc306a1`

## Readable outputs

**Brain age prediction** and **Segmentation QC report** use the subtitle **brainageR · 2.1**.
These names appear through NIPA's generic presentation support in Guided, Expert, workflow output nodes and step output panels. Technical Artifact types remain visible as secondary detail. Output names and models are searchable.

Types, compatibility attributes, filenames, scientific commands and historical Artifact records are unchanged. Presentation metadata belongs to this package's `plugin.yaml`; no plugin-specific frontend branch is required.

## Runtime setup and verification limits

Use **Build SIF with Singularity** (**Install runtime** with Apptainer), or register an existing compatible SIF. The package contains no runtime image, model weights or license. The digest-pinned atlasli/brainage image is third party; it is not published by the brainageR authors.

Strict isolation checks, reproducible archives and clean installation passed. The 46 combined plugin engineering tests exercise simulated containers and runtime-install workers. The display was verified in an isolated GUI. **Full real SIF builds and real MRI predictions remain unverified.**

[plugin.yaml](brainager/plugin.yaml) · [run.py](brainager/run.py) · [All official plugins](../official-plugins.md)
