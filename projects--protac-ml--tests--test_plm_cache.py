import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
from unittest import mock
from models.poi_encoder import plm_embeddings as plm


class CacheTests(unittest.TestCase):
    def test_key_ignores_case_and_whitespace(self):
        self.assertEqual(plm.seq_key(' mkt\n'), plm.seq_key('MKT'))

    def test_clean_sequence_rejects_garbage(self):
        self.assertEqual(plm.clean_sequence('mk t'), 'MKT')
        for bad in ('', 'MK1T', 'MK-T'):
            with self.assertRaises(ValueError):
                plm.clean_sequence(bad)

    def test_get_embeddings_only_computes_missing_and_aligns(self):
        calls = []
        def fake(seqs, **kw):
            calls.append(sorted(seqs))
            return {plm.seq_key(s): np.full(4, len(s), np.float32) for s in seqs}
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(plm, 'embed_sequences', side_effect=fake):
            path = os.path.join(d, 'c.npz')
            a = plm.get_embeddings(['MKT', 'AAAA', 'MKT'], path)
            self.assertEqual(a.shape, (3, 4))
            np.testing.assert_array_equal(a[:, 0], [3, 4, 3])
            b = plm.get_embeddings(['AAAA', 'GGGGG'], path)
            self.assertEqual(calls[1], ['GGGGG'])       # AAAA came from cache
            np.testing.assert_array_equal(b[:, 0], [4, 5])


if __name__ == '__main__':
    unittest.main()
