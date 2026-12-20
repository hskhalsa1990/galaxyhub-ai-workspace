"""Static guards for WrapperModel (no torch needed).

WrapperModel.forward once read self.join_branches, which was never set on that
class, so every forward raised AttributeError. These checks keep that from recurring.
"""
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')


class WrapperModelStaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, 'src', 'models', 'wrapper_model.py'), encoding='utf-8') as fh:
            cls.src = fh.read()
        cls.wrapper = cls.src[cls.src.index('class WrapperModel('):]

    def test_wrapper_forward_does_not_read_undefined_join_branches(self):
        self.assertNotIn('self.join_branches', self.wrapper)

    def test_wrapper_accepts_descriptor_encoder(self):
        init = self.wrapper[:self.wrapper.index('def forward')]
        self.assertIn('descriptor_encoder', init)
        self.assertIn('descriptor_encoder_args', init)

    def test_wrapper_passes_descriptor_encoder_to_protacmodel(self):
        self.assertRegex(self.wrapper, r'descriptor_encoder=self\.descriptor_encoder')

    def test_head_is_sized_after_every_branch(self):
        init = self.wrapper[:self.wrapper.index('# Define head module')]
        self.assertEqual(init.count('head_input_size +='), 4)


if __name__ == '__main__':
    unittest.main()
