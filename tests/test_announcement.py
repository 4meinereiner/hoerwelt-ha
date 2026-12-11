import importlib.util
import pathlib
import unittest

path = pathlib.Path(__file__).parents[1] / "custom_components" / "hoerwelt" / "announcement.py"
spec = importlib.util.spec_from_file_location("hoerwelt_announcement", path)
announcement = importlib.util.module_from_spec(spec)
spec.loader.exec_module(announcement)


class AnnouncementTest(unittest.TestCase):
    def test_signature_is_bound_to_device_action_and_content(self):
        base = dict(key="0b"*32, text="Essen ist fertig.", volume=55, beep=True, now=5000,
                    request_id="0123456789abcdef0123456789abcdef")
        target = "freekiosk/hoerwelt-0123456789abcdef_hw03"
        one = announcement.signed_order(target, "speak", **base)
        two = announcement.signed_order(target + "-other", "speak", **base)
        self.assertEqual(one["expires_ms"], 30000)
        self.assertNotEqual(one["signature"], two["signature"])
        self.assertNotEqual(one["signature"], announcement.signed_order(target, "speak", **dict(base, text="anders"))["signature"])
        with self.assertRaises(ValueError):
            announcement.signed_order(target, "speak", **dict(base, key=""))
        with self.assertRaises(ValueError):
            announcement.signed_order(target, "speak", **dict(base, text="🎧"*211))
