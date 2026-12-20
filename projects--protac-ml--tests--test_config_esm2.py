import os, unittest
import yaml

ROOT = os.path.join(os.path.dirname(__file__), '..')


def _load(name):
    with open(os.path.join(ROOT, name), encoding='utf-8') as fh:
        return yaml.safe_load(fh)


class Esm2ConfigTests(unittest.TestCase):
    def test_esm2_config_uses_embedding_encoder(self):
        cfg = _load('config_esm2.yml')
        enc = cfg['model']['poi_seq_encoder']
        self.assertEqual(enc['class_path'], 'models.poi_encoder.poi_plm_encoder.POIEmbeddingEncoder')
        self.assertEqual(enc['init_args']['input_size'], 480)  # esm2_t12_35M_UR50D

    def test_esm2_config_only_changes_poi_branch(self):
        default, esm = _load('config_default.yml'), _load('config_esm2.yml')
        changed = {k for k in set(default['model']) | set(esm['model'])
                   if default['model'].get(k) != esm['model'].get(k)}
        self.assertEqual(changed, {'poi_seq_encoder'})

    def test_encoder_class_path_resolves_to_a_file(self):
        path = _load('config_esm2.yml')['model']['poi_seq_encoder']['class_path']
        module_parts = path.split('.')[:-1]  # drop the class name
        rel = os.path.join('src', *module_parts) + '.py'
        self.assertTrue(os.path.isfile(os.path.join(ROOT, rel)), rel)


if __name__ == '__main__':
    unittest.main()
