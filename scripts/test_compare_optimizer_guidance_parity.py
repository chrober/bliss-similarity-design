"""Check that the synthetic parity verifier detects constraint violations."""

import pathlib
from contextlib import closing
import sqlite3
import tempfile
import unittest

from compare_optimizer_guidance_parity import verify_preview_constraints


class PreviewConstraintTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = pathlib.Path(self.temp.name) / 'fixture.db'
        with closing(sqlite3.connect(self.database)) as db:
            db.execute('CREATE TABLE TracksV2 (File TEXT, Artist TEXT, Album TEXT)')
            db.executemany('INSERT INTO TracksV2 VALUES (?, ?, ?)', [
                ('a.flac', 'Artist A', 'Album A'),
                ('b.flac', 'Artist B', 'Album B'),
                ('c.flac', 'Artist A', 'Album C'),
                ('d.flac', 'Artist D', 'Album A'),
            ])
            db.commit()
        self.request = {'source_tracks': [{'id': 'source-a', 'database_file': 'a.flac'}],
                        'repeat_windows': {'track': 3, 'artist': 3, 'album': 3}}

    def result(self, *ids):
        return {'selected_track_ids': ['source-a'],
                'selection_preview': {'original_subsequence_preserved': True,
                'unique_membership': True,
                'final_sequence': [{'track_id': track_id,
                                    'kind': 'original' if track_id == 'source-a' else 'bridge'}
                                   for track_id in ids]}}

    def test_valid_sequence(self):
        verify_preview_constraints(self.result('source-a', 'bliss-row-2'), self.request, self.database)

    def test_rejects_repeated_track_artist_and_album(self):
        for track_id, field in [('bliss-row-1', 'track'), ('bliss-row-3', 'artist'),
                                ('bliss-row-4', 'album')]:
            with self.subTest(field=field), self.assertRaisesRegex(AssertionError, field):
                verify_preview_constraints(self.result('source-a', track_id), self.request, self.database)

    def test_rejects_candidate_outside_inventory(self):
        with self.assertRaisesRegex(AssertionError, 'non-inventory'):
            verify_preview_constraints(self.result('source-a', 'bliss-row-999'), self.request, self.database)

    def test_rejects_incorrect_original_order_despite_reported_proof(self):
        result = self.result('source-a', 'bliss-row-2')
        result['selected_track_ids'] = ['different-source']
        with self.assertRaisesRegex(AssertionError, 'order'):
            verify_preview_constraints(result, self.request, self.database)


if __name__ == '__main__':
    unittest.main()
