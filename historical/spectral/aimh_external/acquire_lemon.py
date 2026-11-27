"""Acquire the predeclared LEMON EC inventory and a fixed waveform prefix.

Only public, author-preprocessed EEG is fetched. Range hashes describe the
actual bytes retained; the separately recorded full-file registry hashes are
not represented as verified when only a range is acquired.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
import re
import time
import urllib.request
from pathlib import Path
import numpy as np
from scipy.io import loadmat

ROOT = Path(__file__).resolve().parent
PLAN = ROOT / 'protocol/external_plan_v1_1.json'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def atomic_bytes(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.partial')
    temp.write_bytes(data)
    temp.replace(path)


def fetch(url, target, *, byte_count=None, expected_total=None, expected_hash=None):
    receipt_path = target.with_suffix(target.suffix + '.receipt.json')
    saved_receipt = json.loads(receipt_path.read_text()) if receipt_path.exists() else None
    if saved_receipt is not None:
        assert saved_receipt['url'] == url, f'Changed source URL for saved receipt: {target}'
        if byte_count is not None:
            assert saved_receipt['bytes'] == byte_count, f'Changed requested range size: {target}'
    if target.exists() and receipt_path.exists():
        receipt = saved_receipt
        assert receipt['sha256'] == digest(target), f'Changed cached bytes: {target}'
        if expected_hash is not None:
            assert receipt['sha256'] == expected_hash, f'Cached file differs from pinned source: {target}'
        if byte_count is not None:
            assert target.stat().st_size == byte_count
        return receipt
    if target.exists() and expected_hash and digest(target) == expected_hash:
        receipt = {'url': url, 'bytes': target.stat().st_size, 'sha256': expected_hash,
                   'acquisition': 'already_present_and_hash_verified', 'full_file_hash_verified': True}
        receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
        return receipt
    failures = []
    for attempt in range(3):
        try:
            headers = {'User-Agent': 'EEG-reference-methods-research/1.0'}
            if byte_count is not None:
                headers['Range'] = f'bytes=0-{byte_count - 1}'
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=90) as response:
                status = response.status
                received_headers = dict(response.headers)
                if byte_count is not None:
                    # Exact HTTP range semantics are required, rather than silently
                    # treating a server's full-body response as the requested prefix.
                    assert status == 206, (status, url)
                    assert response.headers['Content-Range'] == f'bytes 0-{byte_count - 1}/{expected_total}'
                    data = response.read(byte_count + 1)
                    assert len(data) == byte_count, (len(data), byte_count)
                else:
                    assert status == 200
                    data = response.read()
            sha = hashlib.sha256(data).hexdigest()
            if expected_hash is not None:
                assert sha == expected_hash, f'Pinned full-file SHA mismatch: {url}'
            if saved_receipt is not None:
                assert sha == saved_receipt['sha256'], f'Download differs from saved source receipt: {url}'
            atomic_bytes(target, data)
            receipt = {'url': url, 'acquired_at_utc': datetime.now(timezone.utc).isoformat(),
                       'http_status': status, 'bytes': len(data), 'sha256': sha,
                       'content_range': received_headers.get('content-range'),
                       'etag': received_headers.get('etag'),
                       'last_modified': received_headers.get('last-modified'),
                       'full_file_hash_verified': expected_hash is not None,
                       'matched_saved_receipt': saved_receipt is not None,
                       'attempt': attempt + 1}
            receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
            return receipt
        except Exception as exc:
            failures.append(f'{type(exc).__name__}: {exc}')
    raise RuntimeError('; '.join(failures))


def acquire_person(subject, plan, registry):
    started = time.monotonic()
    try:
        base = plan['source']['base_url']
        set_name = f'{subject}_EC.set'
        fdt_name = f'{subject}_EC.fdt'
        set_path = ROOT / 'source/headers' / set_name
        # Reuse the outcome-blind header inspection without another transfer.
        pilot = ROOT / 'source' / set_name
        if pilot.exists() and not set_path.exists():
            atomic_bytes(set_path, pilot.read_bytes())
        set_receipt = fetch(base + set_name, set_path, expected_hash=registry.get(set_name))
        eeg = loadmat(set_path, simplify_cells=True)['EEG']
        if float(eeg['srate']) != plan['feature_extraction']['sampling_frequency_hz']:
            raise ValueError(f"Source sampling frequency {float(eeg['srate'])} Hz differs from locked {plan['feature_extraction']['sampling_frequency_hz']} Hz")
        assert int(eeg['trials']) == 1
        assert eeg['data'] == fdt_name
        channels = [str(c['labels']) for c in eeg['chanlocs']]
        assert len(channels) == int(eeg['nbchan']) == len(set(channels))
        assert set(channels).issubset(plan['eligibility']['canonical_channels'])
        total_points = int(eeg['pnts'])
        retained_points = min(total_points, int(eeg['srate'] * plan['feature_extraction']['duration_seconds']))
        nbytes = retained_points * len(channels) * 4
        fdt_path = ROOT / 'source/waveform_prefixes' / f'{subject}_EC_first180s.fdt'
        fdt_receipt = fetch(base + fdt_name, fdt_path, byte_count=nbytes,
                            expected_total=total_points * len(channels) * 4)
        events = eeg.get('event', [])
        if isinstance(events, dict):
            events = [events]
        boundaries = [{'latency_1based': float(e['latency']),
                       'cut_after_n_samples': int(np.floor(float(e['latency']))),
                       'removed_duration_samples': float(e.get('duration', 0))}
                      for e in events if str(e.get('type', '')).lower() == 'boundary']
        metadata = {'participant_id': subject, 'channels': channels,
                    'sampling_frequency': float(eeg['srate']), 'source_n_samples': total_points,
                    'prefix_n_samples': retained_points, 'prefix_seconds': retained_points / float(eeg['srate']),
                    'source_reference_field': str(eeg.get('ref', '')), 'boundaries': boundaries,
                    'set_receipt': set_receipt, 'prefix_receipt': fdt_receipt,
                    'full_fdt_registry_sha256_NOT_verified': registry.get(fdt_name),
                    'set_path': str(set_path.relative_to(ROOT)),
                    'prefix_path': str(fdt_path.relative_to(ROOT)),
                    'extraction_array_contract': 'little-endian float32, Fortran order channels by time; EEGLAB microvolts',
                    'status': 'acquired', 'elapsed_seconds': time.monotonic() - started}
        path = ROOT / 'source/recordings' / f'{subject}.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(metadata, indent=2) + '\n')
        return metadata
    except Exception as exc:
        return {'participant_id': subject, 'status': 'failed', 'error': f'{type(exc).__name__}: {exc}',
                'elapsed_seconds': time.monotonic() - started}


def main(workers):
    plan = json.loads(PLAN.read_text())
    expected = json.loads((ROOT / 'protocol/external_lock_v1_1.json').read_text())['plan_sha256']
    assert digest(PLAN) == expected
    registry = dict(line.split() for line in (ROOT / 'source/pycrostates_registry.txt').read_text().splitlines() if line.strip())
    ids = plan['source']['inventory_subjects']
    rows = []
    manifest_path = ROOT / 'source/acquisition_manifest.json'
    started = datetime.now(timezone.utc).isoformat()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(acquire_person, subject, plan, registry): subject for subject in ids}
        for future in as_completed(futures):
            row = future.result()
            rows.append(row)
            manifest = {'started_at_utc': started, 'updated_at_utc': datetime.now(timezone.utc).isoformat(),
                        'plan_sha256': expected, 'requested_n': len(ids), 'completed_n': len(rows),
                        'records': sorted(rows, key=lambda x: x['participant_id'])}
            manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
            if len(rows) % 10 == 0 or row['status'] != 'acquired' or len(rows) == len(ids):
                print(json.dumps({'completed': len(rows), 'requested': len(ids),
                                  'failed': sum(x['status'] != 'acquired' for x in rows),
                                  'last': row['participant_id'], 'status': row['status'],
                                  'error': row.get('error')}), flush=True)
    assert digest(PLAN) == expected


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=8)
    main(parser.parse_args().workers)
