"""Known Android MQTT Discovery IDs (Hörwelt contract 1)."""

import re
from dataclasses import dataclass

PACKAGE = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+")


@dataclass(frozen=True)
class Function:
    category: str
    replacement: str = ""

    @property
    def retire(self):
        return self.category != "status"


def catalog(*groups):
    return {
        (domain, name): Function(category, replacement)
        for domain, names, category, replacement in groups
        for name in names.split()
    }


RULES = catalog(
    ("sensor", "remaining effective_limit rule_revision block_reasons", "status", "snapshot"),
    ("number", "bonus", "admin", "manage:bonus_add"),
    ("text", "schedule", "admin", "manage:week_profile"),
    ("text", "travel", "admin", "manage:travel_until"),
)
ROOT = RULES | catalog(
    ("sensor", "battery_level brightness wifi_ssid wifi_signal light_sensor ip_address app_version "
     "memory_used storage_free current_url volume device_manufacturer device_model android_version processor uptime",
     "status", "diag"),
    ("binary_sensor", "screen_on screensaver_active battery_charging kiosk_mode device_owner motion_detected", "status", "diag"),
    ("sensor", "total_listened observed_gap", "status", "device"),
    ("binary_sensor", "media_permission device_effective_block", "status", "device"),
    ("sensor", "screen_used", "status", "screen"),
    ("binary_sensor", "teams_installed teams_prepared teams_supervised teams_screen_exempt", "status", "teams"),
    ("sensor", "teams_permissions", "status", "teams"),
    ("number", "device_limit screen_limit", "admin", "manage:limit_minutes"),
    ("number", "screen_bonus", "admin", "manage:bonus_add"),
    ("switch", "limits_enabled", "admin", "manage:limits_enabled"),
    ("switch", "device_blocked", "admin", "manage:blocked"),
    ("number", "brightness_control", "admin", "manage:brightness"),
    ("number", "volume_control", "comfort", "player"),
    ("button", "media_play media_pause media_stop remote_playpause", "comfort", "player"),
    ("text", "tts", "admin", "announce"),
    ("button", "reload reboot clear_cache lock remote_up remote_down remote_left remote_right "
     "remote_select remote_back remote_home remote_menu", "retired", ""),
    ("text", "navigate_url toast keyboard_key keyboard_combo keyboard_text", "retired", ""),
    ("switch", "screen_power screensaver motion_always_on", "retired", ""),
    ("button", "wake", "comfort", ""),
    ("number", "screenshot_interval camera_interval", "privacy", ""),
    ("switch", "screenshot_auto camera_auto", "privacy", ""),
    ("button", "screenshot_capture camera_front_capture camera_back_capture camera_capture_front camera_capture_back", "privacy", ""),
    ("image", "screenshot_image camera_front_image camera_back_image", "privacy", ""),
    ("camera", "screenshot_cam camera_front_cam camera_back_cam", "privacy", ""),
)
APP = RULES | catalog(
    ("sensor", "time_used time_remaining playback title position duration speed listened enforcement actions", "status", "snapshot"),
    ("binary_sensor", "time_active", "status", "snapshot"),
    ("select", "time_category", "admin", "manage:category"),
    ("button", "open", "admin", "manage:open"),
    ("switch", "blocked", "admin", "manage:blocked"),
    ("number", "limit", "admin", "manage:limit_minutes"),
    ("button", "play pause stop next previous", "comfort", "player"),
    ("button", "fast_forward rewind", "retired", ""),
)
