import importlib.util
import pathlib
import unittest

path = pathlib.Path(__file__).parents[1] / "custom_components" / "hoerwelt" / "protocol.py"
spec = importlib.util.spec_from_file_location("hoerwelt_protocol", path)
protocol = importlib.util.module_from_spec(spec)
spec.loader.exec_module(protocol)


class ProtocolTest(unittest.TestCase):
    def test_isolated_device_keys(self):
        first = protocol.device_id("freekiosk/hoerwelt-0123456789abcdef_hw03")
        second = protocol.device_id("freekiosk/hoerwelt-fedcba9876543210_hw03")
        self.assertNotEqual(first, second)
        self.assertEqual(first, protocol.device_id("different/base/hoerwelt-0123456789abcdef_hw03"))
        for bad in ("freekiosk/#", "+/hoerwelt-0123456789abcdef_hw03", "freekiosk//hoerwelt-invalid"):
            with self.assertRaises(ValueError):
                protocol.device_id(bad)

    def test_play_permission_and_observed_media(self):
        snapshot = protocol.decode('{"allow_control":true,"play_allowed":false,"supported_actions":6,"estimated_position_ms":3500}')
        self.assertFalse(protocol.can_dispatch(snapshot, "play"))
        self.assertTrue(protocol.can_dispatch(snapshot, "pause"))
        self.assertEqual(protocol.seconds(snapshot["estimated_position_ms"]), 3.5)
        self.assertIsNone(protocol.seconds(float("inf")))
        self.assertEqual(protocol.decode("[]"), {})
        self.assertEqual(protocol.decode("broken"), {})


if __name__ == "__main__":
    unittest.main()
