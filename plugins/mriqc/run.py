#!/usr/bin/env python3
"""NIPA MRIQC participant adapter. No NIPA or neuroimaging imports required."""
import json
from decimal import Decimal, InvalidOperation
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

PORTS = {"T1w": "anat", "T2w": "anat", "bold": "func", "dwi": "dwi"}


def memory_argument(env):
    # MRIQC 26.1.1 accepts integer quantities, with decimal SI unit scales.
    try:
        gb = (Decimal(env["NIPA_MEMORY_GB"]) if env.get("NIPA_MEMORY_GB")
              else Decimal(env.get("NIPA_MEMORY_MB", "16384")) / 1024)
    except InvalidOperation as exc:
        raise ValueError("Invalid MRIQC memory request") from exc
    if not gb.is_finite() or gb < Decimal("0.001"):
        raise ValueError("MRIQC requires a positive memory request of at least 1 MB")
    if gb == int(gb):
        return f"{int(gb)}G"
    return f"{int(gb * 1000)}M"


def inputs():
    for suffix in PORTS:
        prefix = "NIPA_INPUT_" + suffix.upper()
        count = int(os.getenv(prefix + "_COUNT", "0"))
        names = [prefix + "_PATH_" + str(i + 1) for i in range(count)]
        if not names and os.getenv(prefix + "_PATH"):
            names = [prefix + "_PATH"]
        for name in names:
            yield suffix, Path(os.environ[name])


def stage(root, data, subject, session):
    def copy(path):
        rel = path.relative_to(root)
        if not path.resolve(strict=True).is_relative_to(root):
            raise ValueError(f"Input outside BIDS root: {rel}")
        dest = data / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copyfile(path, dest)

    copy(root / "dataset_description.json")
    scans = {}
    for suffix, path in inputs():
        path = path if path.is_absolute() else root / path
        rel = path.relative_to(root)
        stem = path.name.removesuffix(".gz").removesuffix(".nii")
        folder = Path(subject)
        prefix = subject + "_"
        if session != "no-session":
            folder /= session
            prefix += session + "_"
        if (rel.parent != folder / PORTS[suffix] or not stem.startswith(prefix)
                or not stem.endswith("_" + suffix) or not path.name.endswith((".nii", ".nii.gz"))
                or stem in scans):
            raise ValueError(f"Unexpected or duplicate raw BIDS scan for {subject}/{session}: {rel}")
        scans[stem] = suffix
        copy(path)
        # Preserve BIDS metadata inheritance without exposing other scans.
        entities = set(stem.split("_")[:-1])
        directory = path.parent
        while True:
            for sidecar in directory.glob("*" + suffix + ".json"):
                parts = sidecar.stem.split("_")
                if parts[-1] == suffix and set(parts[:-1]) <= entities:
                    copy(sidecar)
            if directory == root:
                break
            directory = directory.parent
        if suffix == "dwi":
            for ext in (".bval", ".bvec"):
                copy(path.with_name(stem + ext))
    if not scans:
        raise ValueError("Select a BIDS session with raw T1w, T2w, BOLD or DWI scans.")
    return scans


def check_results(out, scans):
    reports = [p for p in out.rglob("sub-*.html") if p.stat().st_size]
    metrics = {p.name.removesuffix("+iqms.parquet"): p for p in out.rglob("*+iqms.parquet")}
    if set(metrics) != set(scans):
        raise ValueError(f"Unexpected MRIQC output set. Missing or extra scans: {sorted(set(metrics) ^ set(scans))}")
    for stem, path in metrics.items():
        with path.open("rb") as stream:
            if stream.read(4) != b"PAR1" or path.stat().st_size < 12:
                raise ValueError(f"Invalid metrics file for {stem}")
            stream.seek(-4, 2)
            if stream.read() != b"PAR1":
                raise ValueError(f"Truncated metrics for {stem}")
        if not isinstance(json.loads(path.with_suffix(".json").read_text()), dict):
            raise ValueError(f"Invalid IQM metadata for {stem}")
        if not any(report_key(p.stem.split("+")[0]) == report_key(stem) for p in reports):
            raise ValueError(f"Missing visual report for {stem}")


def report_key(name):
    # MRIQC groups echoes and complex-image parts into the same report.
    return re.sub(r"run-0+(?=\d)", "run-", re.sub(r"_(echo|part)-[^_]+", "", name))


def publish(out, dest, subject, session):
    # The NIPA filename parser strips sub-/ses- and overrides folder entities.
    # Keep target identity in the folders and acquisition entities in filenames.
    prefix = subject + "_" + (session + "_" if session != "no-session" else "")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as staging:
        staged = Path(staging) / "results"
        for pattern in ("*+iqms.parquet", "*+iqms.json", "sub-*.html"):
            for src in out.rglob(pattern):
                if not src.name.startswith(prefix):
                    raise ValueError(f"Unexpected output target: {src.name}")
                directory = "reports" if src.suffix == ".html" else src.parent.name
                path = staged / directory / src.name.removeprefix(prefix)
                path.parent.mkdir(parents=True, exist_ok=True)
                if path.exists():
                    raise ValueError(f"Duplicate output: {path.name}")
                shutil.copyfile(src, path)
        staged.rename(dest)


def run(subject, session):
    attempt = os.environ["NIPA_ATTEMPT_ID"]
    if not (re.fullmatch("sub-[A-Za-z0-9]+", subject)
            and re.fullmatch("ses-[A-Za-z0-9]+|no-session", session)
            and re.fullmatch("[A-Za-z0-9_-][A-Za-z0-9_.-]*", attempt)):
        raise ValueError("Choose a BIDS subject/session target in Data.")
    root = Path(os.environ["BIDS_ROOT"]).resolve(strict=True)
    runtime = os.environ["NIPA_CONTAINER_RUNTIME"]
    image = Path(os.environ["MRIQC_SIF"]).resolve(strict=True)
    if Path(runtime).name not in {"apptainer", "singularity"} or not image.is_file():
        raise ValueError("Configure Singularity or Apptainer and MRIQC 26.1.1 in Plugin Store.")
    dest = Path(os.environ["NIPA_OUTPUT_DIR"]).resolve() / subject / session / attempt
    work = Path(os.environ["NIPA_EXECUTION_WORK_DIR"]).resolve(strict=True)
    if dest.is_relative_to(root) or work.is_relative_to(root) or dest.exists():
        raise ValueError("Use fresh output and scratch directories outside the raw BIDS dataset.")
    cpus = int(os.getenv("NIPA_CPUS", "4"))
    memory = memory_argument(os.environ)
    with tempfile.TemporaryDirectory(dir=work, prefix="mriqc-") as tmp:
        scratch = Path(tmp)
        data, out = scratch / "data", scratch / "out"
        out.mkdir()
        (scratch / "work").mkdir()
        scans = stage(root, data, subject, session)
        cmd = [runtime, "run", "--cleanenv", "--containall", "--pwd", "/work",
               "--bind", f"{data}:/data:ro", "--bind", f"{out}:/out",
               "--bind", f"{scratch / 'work'}:/work",
               "--env", "TEMPLATEFLOW_HOME=/home/mriqc/.cache/templateflow",
               str(image), "/data", "/out", "participant", "--participant-label", subject[4:],
               "-m", *sorted(set(scans.values())), "--no-sub", "--notrack", "--no-datalad-get",
               "--nprocs", str(cpus), "--omp-nthreads", str(min(cpus, 4)),
               "--mem", memory, "-w", "/work"]
        if session != "no-session":
            cmd.extend(["--session-id", session[4:]])
        print(f"MRIQC participant QC for {len(scans)} scan(s)", flush=True)
        subprocess.run(cmd, check=True, cwd=scratch)
        check_results(out, scans)
        publish(out, dest, subject, session)
        print(f"MRIQC results: {dest}")


if __name__ == "__main__":
    try:
        run(*sys.argv[1:3])
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"MRIQC failed: {exc}")
