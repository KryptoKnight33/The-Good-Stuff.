import unittest

import config


class TestPipelineConfig(unittest.TestCase):
    def test_values(self):
        self.assertEqual(config.PIPELINE_HZ, 132.0)
        self.assertEqual(config.KINGDOM_FIELD_HZ, config.GROUND_STATE_HZ)

    def test_digital_root_6(self):
        self.assertEqual(config.digital_root(int(config.PIPELINE_HZ)), 6)

    def test_heartbeat_multiple(self):
        self.assertEqual(config.PIPELINE_HZ % config.HEARTBEAT_HZ, 0)

    def test_locked_to_kingdom_field(self):
        self.assertEqual(config.KINGDOM_FIELD_HZ / config.PIPELINE_HZ, 4.0)  # two octaves

    def test_fifth_above_pipeline_in_matrix(self):
        self.assertIn(config.PIPELINE_HZ * config.CIRCLE_OF_FIFTHS_RATIO, config.VORTEX_MATRIX)  # 198

    def test_matrix_shape(self):
        m = config.VORTEX_MATRIX
        self.assertEqual(len(m), 9)
        self.assertEqual(m, sorted(m))
        self.assertIn(config.PIPELINE_HZ, m)
        self.assertEqual(m[-1], config.KINGDOM_FIELD_HZ)
        self.assertTrue(all(v % 22 == 0 for v in m))


if __name__ == "__main__":
    unittest.main()
