"""Compare trusted released and v3 optimizer binaries on synthetic inputs only.

Example: python scripts/compare_optimizer_guidance_parity.py --optimizer-repo
    D:/LMS/bliss-playlist-optimizer --release path/to/released-executable
    --v3 path/to/spiv3-executable

The caller is responsible for selecting and verifying the binary revisions.
No installed binaries, real libraries, playlists, or player queues are changed.
"""

import argparse
from contextlib import closing
import json
import pathlib
import sqlite3
import subprocess
import sys
import tempfile


def run(executable, repo, mode, request, trusted=False):
    command = [str(executable), mode, '--request', str(request)]
    if trusted:
        command.append('--trusted-request')
    result = subprocess.run(command, cwd=repo, capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise RuntimeError(f'{command[0]} {mode} exited {result.returncode}: {result.stderr}')
    return json.loads(result.stdout)


def verify_preview_constraints(result, request, database):
    preview = result.get('selection_preview') or {}
    if not preview.get('original_subsequence_preserved') or not preview.get('unique_membership'):
        raise AssertionError('Sequence or membership proof missing')
    source = {track['id']: track['database_file'] for track in request['source_tracks']}
    actual_sources = [entry['track_id'] for entry in preview['final_sequence']
                      if entry['kind'] == 'original']
    if actual_sources != result['selected_track_ids']:
        raise AssertionError('Original track order is not preserved')
    with closing(sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        rows = {rowid: (file, artist, album) for rowid, file, artist, album in
                db.execute('SELECT rowid, File, Artist, Album FROM TracksV2')}
    files = {file: (file, artist, album) for file, artist, album in rows.values()}
    sequence = []
    for entry in preview['final_sequence']:
        track_id = entry['track_id']
        if track_id in source:
            track = files.get(source[track_id])
        elif track_id.startswith('bliss-row-'):
            track = rows.get(int(track_id.removeprefix('bliss-row-')))
        else:
            track = None
        if track is None:
            raise AssertionError(f'Unknown or non-inventory track: {track_id}')
        sequence.append(track)
    if len({track[0] for track in sequence}) != len(sequence):
        raise AssertionError('A track occurs more than once in the final sequence')
    for index, track in enumerate(sequence):
        for field, column in [('track', 0), ('artist', 1), ('album', 2)]:
            window = request['repeat_windows'][field]
            for previous in sequence[max(0, index - window):index]:
                if track[column] and track[column] == previous[column]:
                    raise AssertionError(f'{field} repeat window violated at position {index}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--optimizer-repo', type=pathlib.Path, required=True)
    parser.add_argument('--release', type=pathlib.Path, required=True)
    parser.add_argument('--v3', type=pathlib.Path, required=True)
    args = parser.parse_args()
    repo = args.optimizer_repo.resolve(strict=True)
    binaries = {'release': args.release.resolve(strict=True), 'v3': args.v3.resolve(strict=True)}
    fixtures = repo / 'fixtures' / 'synthetic'
    provider = pathlib.Path(__file__).resolve().parent / 'fixtures' / 'parity_guidance_provider.py'
    provider.resolve(strict=True)

    cases = ['adaptive-scoring-request.json', 'automatic-preview-request.json',
             'exact-count-request.json', 'exact-count-infeasible-request.json',
             'preserve-multi-track-gap-request.json']
    for name in cases:
        mode = 'route' if name == 'adaptive-scoring-request.json' else 'bridge'
        results = {label: run(binary, repo, mode, fixtures / name)
                   for label, binary in binaries.items()}
        if results['release'] != results['v3']:
            raise AssertionError(f'Guidance-disabled outputs differ for {name}')
        print(f'PASS guidance-disabled {name}: complete output equal')

    with tempfile.TemporaryDirectory(prefix='optimizer-guidance-parity-') as temp:
        for name in ['automatic-preview-request.json', 'exact-count-request.json']:
            base = json.loads((fixtures / name).read_text(encoding='utf-8'))
            results = {}
            for label, binary in binaries.items():
                version = 2 if label == 'release' else 3
                request = dict(base)
                request['guidance_addons'] = [{
                    'id': 'parity-provider', 'program': sys.executable,
                    'args': [str(provider), str(version)], 'spi_version': version,
                    'timeout_ms': 10000,
                }]
                request['guidance_policy'] = [
                    {'provider_id': 'parity-provider', 'channel': 'rating', 'weight': 0.75}
                ]
                path = pathlib.Path(temp) / f'{label}-{name}'
                path.write_text(json.dumps(request), encoding='utf-8')
                result = run(binary, repo, 'bridge', path, trusted=True)
                diagnostics = result.get('guidance_addon_diagnostics', [])
                if len(diagnostics) != 1 or diagnostics[0].get('accepted_signals', 0) <= 0:
                    raise AssertionError(f'{name} {label}: provider produced no accepted signals: {diagnostics}')
                preview = result.get('selection_preview') or {}
                verify_preview_constraints(result, request, fixtures / 'bliss.db')
                contributions = [item for decision in preview.get('decisions', [])
                                 for item in (decision.get('selected_bridge') or {}).get('guidance_contributions', [])]
                if not any(item.get('contribution', 0) > 0 for item in contributions):
                    raise AssertionError(f'{name} {label}: no positive selected contribution')
                results[label] = result
            # Requests differ in SPI version/provider arguments and the v3 result
            # additionally reports reader lifecycle. Compare everything else.
            for result in results.values():
                result.pop('request_sha256', None)
                result.pop('guidance_reader_lifecycle', None)
            if results['release'] != results['v3']:
                differing = sorted(k for k in results['release'].keys() | results['v3'].keys()
                                   if results['release'].get(k) != results['v3'].get(k))
                raise AssertionError(f'Guidance-enabled outputs differ for {name}: {differing}')
            print(f'PASS guidance-enabled {name}: outputs and selected positive contribution equal')


if __name__ == '__main__':
    main()
