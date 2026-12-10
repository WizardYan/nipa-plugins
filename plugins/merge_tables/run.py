#!/usr/bin/env python3
"""Append selected CSV resources using the portable NIPA input manifest only."""
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from urllib.parse import unquote, urlparse


SOURCE_COLUMNS = ('nipa_source_artifact_id', 'nipa_source_execution_id',
                  'nipa_source_workflow_run_id', 'nipa_source_producer',
                  'nipa_source_file', 'nipa_source_row')


def fingerprint(path):
    value = path.stat()
    return (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def checksum(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def local_csv(binding):
    primary = [item for item in binding.get('resources', []) if item.get('role') == 'primary']
    if len(primary) != 1:
        raise ValueError('Each selected table must have exactly one primary resource')
    locator = primary[0]['locator']
    parsed = urlparse(locator['uri'])
    if locator.get('backend') != 'local' or parsed.scheme != 'file' or parsed.netloc not in ('', 'localhost'):
        raise ValueError('Only local CSV resources are supported')
    if parsed.query or parsed.fragment:
        raise ValueError('Invalid CSV file URI')
    path = Path(unquote(parsed.path)).resolve(strict=True)
    if path.suffix.lower() != '.csv' or not path.is_file():
        raise ValueError(f'Selected input is not a CSV file: {path.name}')
    return path


def read_header(reader, path):
    header = next(reader, None)
    if not header or any(not column or column != column.strip() or '\x00' in column for column in header):
        raise ValueError(f'Missing or invalid CSV header: {path.name}')
    if len(set(header)) != len(header):
        raise ValueError(f'Duplicate CSV column names: {path.name}')
    if set(header) & set(SOURCE_COLUMNS):
        raise ValueError(f'Reserved provenance column in input: {path.name}')
    return header


def selection(manifest):
    scope = manifest.get('target_scope', {})
    ids = scope.get('artifact_ids', [])
    if scope.get('kind') not in {'artifact-set', 'group'} or not ids or len(ids) != len(set(ids)):
        raise ValueError('Select CSV Artifacts in Data and choose Use in Analysis')
    key = f"{manifest['subject']}/{manifest['session']}"
    port = manifest.get('bindings', {}).get('tables', {})
    raw = port.get('targets', {}).get(key, [])
    bindings = raw if isinstance(raw, list) else [raw]
    if port.get('source') != 'artifact' or len(bindings) != len(ids) or {item.get('artifact_id') for item in bindings} != set(ids):
        raise ValueError('Every selected Artifact must resolve to the tables input; no inputs may be omitted')
    metadata = manifest.get('artifacts', {})
    result = []
    for item in sorted(bindings, key=lambda value: value['artifact_id']):
        aid = item['artifact_id']
        artifact = metadata.get(aid)
        if not artifact or artifact.get('id') != aid:
            raise ValueError('Input metadata is unavailable; use a NIPA build supporting input Artifact snapshots')
        if artifact.get('type') != 'table' and not artifact.get('type', '').startswith('table.'):
            raise ValueError(f'Selected Artifact is not a table: {aid}')
        result.append((artifact, local_csv(item)))
    return result


def identity(value, key):
    """Compare BIDS labels without changing nonempty CSV values."""
    value = str(value or '').strip()
    prefix = {'subject': 'sub-', 'session': 'ses-'}[key]
    return value[len(prefix):] if value.startswith(prefix) else value


def bind_identity(values, entities, path):
    for key in ('subject', 'session'):
        expected = str(entities.get(key) or '')
        supplied = values.get(key, '')
        if identity(supplied, key) and identity(expected, key) and identity(supplied, key) != identity(expected, key):
            raise ValueError(f'CSV {key} conflicts with Artifact metadata: {path.name}')
        values[key] = supplied if identity(supplied, key) else expected


def prepare_sources(sources, directory, schema_policy, duplicate_policy):
    """Freeze inputs before parsing; the published hash describes parsed bytes."""
    columns, prepared, seen = [], [], {}
    for number, (artifact, path) in enumerate(sources):
        entities = artifact.get('entities') or {}
        pair = tuple(identity(entities.get(key), key) for key in ('subject', 'session'))
        # Unknown identities do not establish that two files belong to one sample.
        if pair[0] and duplicate_policy == 'error' and pair in seen:
            raise ValueError(f'Multiple selected tables for subject/session {pair}: {seen[pair]}, {artifact["id"]}. Choose one or explicitly Keep all.')
        if pair[0]:
            seen[pair] = artifact['id']
        before = fingerprint(path)
        digest = checksum(path)
        snapshot = directory / f'{number}.csv'
        shutil.copyfile(path, snapshot)
        if before != fingerprint(path) or checksum(snapshot) != digest:
            raise ValueError(f'Input changed while reading: {path.name}')
        with snapshot.open(encoding='utf-8-sig', newline='') as stream:
            header = read_header(csv.reader(stream, strict=True), path)
        data_columns = [column for column in header if column not in {'subject', 'session'}]
        if schema_policy == 'strict' and prepared and set(data_columns) != set(prepared[0]['data_columns']):
            raise ValueError(f'CSV columns differ: {path.name}. Choose Keep all columns to merge differing schemas.')
        columns.extend(column for column in data_columns if column not in columns)
        prepared.append(dict(artifact=artifact, path=path, snapshot=snapshot, header=header,
                             data_columns=data_columns, fingerprint=before, sha256=digest))
    return columns, prepared


def merge(manifest, destination, *, schema_policy='strict', duplicate_policy='error'):
    """Publish a complete CSV and provenance sidecar, or leave no result folder."""
    if schema_policy not in {'strict', 'union'} or duplicate_policy not in {'error', 'keep_all'}:
        raise ValueError('Invalid merge policy')
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError('A result already exists for this attempt')
    sources = selection(manifest)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.merge-', dir=destination.parent) as temporary:
        columns, prepared = prepare_sources(sources, Path(temporary), schema_policy, duplicate_policy)
        work = Path(temporary)/'result';work.mkdir()
        output = work/'merged.csv'
        provenance = {'schema': 'nipa.table-merge/v1', 'execution_id': manifest.get('execution_id'),
            'attempt_id': manifest.get('attempt_id'), 'workflow_run_id': manifest.get('workflow_run_id'),
            'parameters': {'schema_policy': schema_policy, 'duplicate_policy': duplicate_policy},
            'source_artifact_ids': [artifact['id'] for artifact, _ in sources], 'sources': [], 'rows': 0}
        fields = ['subject', 'session', *columns, *SOURCE_COLUMNS]
        with output.open('x', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n');writer.writeheader()
            for source in prepared:
                artifact, path = source['artifact'], source['path']
                entities, origin = artifact.get('entities', {}), artifact.get('provenance', {})
                generator = origin.get('generator') or {}
                count = 0;start = provenance['rows'] + 1
                with source['snapshot'].open(encoding='utf-8-sig', newline='') as incoming:
                    reader = csv.reader(incoming, strict=True)
                    if read_header(reader, path) != source['header']:
                        raise ValueError(f'Input header changed: {path.name}')
                    for row in reader:
                        if not row:continue
                        if len(row) != len(source['header']):
                            raise ValueError(f'Malformed CSV row in {path.name}, line {reader.line_num}')
                        values = dict(zip(source['header'], row))
                        if any('\x00' in value for value in row):raise ValueError(f'NUL byte in CSV: {path.name}')
                        bind_identity(values, entities, path)
                        values.update(zip(SOURCE_COLUMNS, (artifact['id'], origin.get('execution_id') or '',
                            origin.get('workflow_run_id') or '', generator.get('transformation') or '',
                            str(path), str(count + 1))))
                        writer.writerow(values);count += 1;provenance['rows'] += 1
                if not count:raise ValueError(f'CSV contains no data rows: {path.name}')
                if source['fingerprint'] != fingerprint(path):
                    raise ValueError(f'Input changed while merging: {path.name}')
                provenance['sources'].append({'artifact': artifact, 'path': str(path), 'sha256': source['sha256'],
                    'rows': count, 'output_row_start': start, 'output_row_end': provenance['rows']})
            stream.flush();os.fsync(stream.fileno())
        # Recheck all earlier inputs as well before publishing the complete pair.
        for source in prepared:
            if source['fingerprint'] != fingerprint(source['path']):
                raise ValueError(f'Input changed before publication: {source["path"].name}')
        provenance.update(columns=fields, output_sha256=checksum(output))
        (work/'merge_provenance.json').write_text(json.dumps(provenance, indent=2, sort_keys=True)+'\n', encoding='utf-8')
        # A unique execution/attempt destination avoids overwriting other runs.
        if destination.exists():raise FileExistsError(destination)
        os.rename(work, destination)
    return provenance


def main():
    manifest = json.loads(Path(os.environ['NIPA_INPUT_MANIFEST']).read_text(encoding='utf-8'))
    parameters = json.loads(os.environ.get('NIPA_PARAMETERS_JSON') or '{}')
    if set(parameters) - {'schema_policy', 'duplicate_policy'}:raise ValueError('Unknown merge parameter')
    identifiers = [os.environ['NIPA_EXECUTION_ID'], os.environ['NIPA_ATTEMPT_ID']]
    if any(not re.fullmatch(r'[A-Za-z0-9_-]{1,160}', value) for value in identifiers):
        raise ValueError('Invalid execution/attempt identity')
    destination = Path(os.environ['NIPA_OUTPUT_DIR'])/'collections'/identifiers[0]/identifiers[1]
    report = merge(manifest, destination, **parameters)
    print(f'Merged {len(report["sources"])} CSV Artifacts and {report["rows"]} rows: {destination / "merged.csv"}')


if __name__ == '__main__':
    try:main()
    except (ValueError, OSError, KeyError, csv.Error, UnicodeError) as error:
        print(f'Merge tables failed: {error}', file=sys.stderr);sys.exit(1)
