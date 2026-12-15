"""Build the native-card export using actual HA entity IDs."""

import json

from .entities import scope_key, STAT_FIELDS
from .runtime import NOTICES, TEAMS

TITLES = ("Übersicht", "Zeitverwaltung", "Wochenplanung", "Mediensteuerung",
          "Sprache und Durchsagen", "App-Verwaltung", "Familienkommunikation", "Statistik", "System und Diagnose")


def render(devices):
    views = [{"title": title, "path": f"h1-{index}", "cards": []} for index, title in enumerate(TITLES, 1)]
    for device in devices:
        add_device(views, device)
    if len(devices) >= 2:
        first = devices[0]
        all_ids = [device.entry.entry_id for device in devices]
        for view, label, action in (
            (1, "Entwurf als Zusatzzeit für beide Geräte anwenden", "bonus_add"),
            (3, "Beide pausieren", "pause_all"),
            (4, "Durchsage an alle Hörwelt-Geräte", "speak"),
            (4, "Durchsagen auf allen Geräten stoppen", "stop"),
        ):
            views[view]["cards"].append(button(label, first, action, targets=all_ids))
    return {"title": "Hörwelt Elternzentrale", "views": views}


def button(label, device, operation, **data):
    return {"type": "button", "show_icon": False, "name": label, "tap_action": {
        "action": "perform-action", "perform_action": "hoerwelt.manage",
        "data": {"device": device.entry.entry_id, "operation": operation, **data},
    }}


def group(title, rows):
    return {"type": "entities", "title": title, "show_header_toggle": False, "entities": rows}


def active_apps_card(entity_ids, online_id):
    """Render only current, valid activity reports; do not infer foreground focus."""
    content = "\n".join((
        f"{{% set apps = {json.dumps(entity_ids)} %}}",
        f"{{% set online = {json.dumps(online_id or '')} %}}",
        "{% set ns = namespace(active=[], known=0) %}",
        "{% for entity in apps %}",
        "{% set activity = state_attr(entity, 'usage_active') %}",
        "{% if has_value(entity) and activity is boolean %}",
        "{% set ns.known = ns.known + 1 %}",
        "{% if activity is sameas true %}",
        "{% set name = state_attr(entity, 'app') or state_attr(entity, 'friendly_name') or entity %}",
        "{% set ns.active = ns.active + [name] %}",
        "{% endif %}",
        "{% endif %}",
        "{% endfor %}",
        "{% if online and is_state(online, 'offline') %}",
        "Gerät offline.",
        "{% elif not apps %}",
        "Keine freigegebenen Apps im Export.",
        "{% elif ns.active %}",
        "**{{ ns.active | join(', ') | e }}**",
        "{% elif ns.known == 0 %}",
        "Keine aktuellen Nutzungsdaten.",
        "{% elif ns.known < (apps | count) %}",
        "Keine aktive App erkannt (Daten unvollständig).",
        "{% else %}",
        "Keine aktive App erkannt.",
        "{% endif %}",
        "",
        "Auch Medienwiedergabe im Hintergrund zählt als aktiv.",
    ))
    return {"type": "markdown", "title": "Aktive Apps", "content": content}


def add_device(views, device):
    def id_of(key):
        entity = device.entities.get(key)
        return entity.entity_id if entity else None

    def rows(*keys):
        return [entity for key in keys if (entity := id_of(key))]

    def attr(key, attribute, title):
        return {"type": "attribute", "entity": id_of(key), "attribute": attribute, "name": title}

    def attrs(key, fields):
        return [attr(key, field, label) for field, label in fields if id_of(key)]

    def add(view, *cards):
        views[view]["cards"].append({"type": "vertical-stack", "cards": list(cards)})

    def call(label, op, **data):
        return button(label, device, op, **data)

    def scope_rows(scope):
        key = scope_key(scope)
        return rows(key) + attrs(key, [
            ("active_base_minutes", "Tageslimit heute (Min.)"), ("used_seconds", "Verbraucht (Sek.)"),
            ("bonus_minutes", "Bonus (Min.)"), ("grant_seconds", "Zusatzfreigabe (Sek.)"),
            ("combined_block_reasons" if scope in device.apps else "block_reasons", "Sperrgründe"),
        ])

    title = device.entry.title
    player = device.player.entity_id if device.player else None
    add(0, group(title, rows("online", "device", "screen", "diag") + attrs("diag", [("percent", "Akku (%)")])),
        active_apps_card(rows(*(scope_key(scope) for scope in sorted(device.apps))),
                         id_of(scope_key("online"))))
    add(1, group(title, scope_rows("device") + scope_rows("screen") +
                 rows("scope", "limit", "bonus", "blocked", "enabled", "result")),
        call("Limit übernehmen", "limit_minutes"), call("Zusatzzeit vergeben", "bonus_add"),
        call("Manuelle Sperre übernehmen", "blocked"), call("Tageslimit-Hauptschalter übernehmen", "limits_enabled"))
    add(2, group(title, rows("scope", "week", "windows", "travel", "source_day", "target_day", "result") +
                 attrs("device", [("weekly_limits", "Hörbudgets Mo–So"), ("schedule", "Hörzeitfenster")]) +
                 attrs("screen", [("weekly_limits", "Bildschirmbudgets Mo–So"), ("schedule", "Bildschirmzeitfenster")])),
        {"type": "markdown", "content": "Sieben Werte Mo–So mit Komma. 0 unbegrenzt, - übernimmt das Standardlimit. "
         "Fenster z. B. 1@07:00-11:00;1@14:00-19:00. Reiseausnahme bis JJJJ-MM-TT, heute oder off."},
        call("Gerätestand laden", "week_load"), call("Tag kopieren", "week_copy"),
        call("Entwurf speichern", "week_profile"), call("Reiseausnahme übernehmen", "travel_until"),
        *(call("Plan laden von " + other.entry.title, "week_load", source=other.entry.entry_id)
          for other in device.hass.data["hoerwelt_h11"].values() if other is not device))
    if player:
        add(3, {"type": "media-control", "entity": player},
            *(call("Öffnen: " + name, "open", package=scope)
              for scope, name in sorted(device.apps.items()) if scope != TEAMS))
    notice_controls = [key for name in NOTICES for key in ("notify_" + name, "message_" + name)]
    add(4, group(title, rows("message", "announce_volume", "beep") +
                ([attr("online", "announcement_pairing", "Schlüssel hinterlegt")] if id_of("online") else []) +
                ([{"type": "attribute", "entity": player, "attribute": "hoerwelt_announcement",
                   "name": "Letzte Durchsage"}] if player else [])),
        call("Durchsage senden / wiederholen", "speak"), call("Durchsage stoppen", "stop"),
        group("Schnelltexte", rows(*(f"quick_{i}" for i in range(1, 7)))),
        *(call(f"Schnelltext {i} senden", "speak", quick=i) for i in range(1, 7)),
        group("Automatische Ansagen", rows("warn", *notice_controls)))
    add(5, group(title, rows("scope", "category", "limit", "bonus", "blocked", "result")),
        call("Kategorie übernehmen", "category"), call("App-Limit übernehmen", "limit_minutes"),
        call("App-Zusatzzeit vergeben", "bonus_add"), call("App-Sperre übernehmen", "blocked"),
        *(group(name, scope_rows(scope) + attrs(scope_key(scope), [
            ("category", "Kategorie"), ("installed", "Eingerichtet"), ("schedule", "Wochenfenster"),
        ])) for scope, name in sorted(device.apps.items()) if id_of(scope_key(scope))))
    add(6, group(title, rows("teams") + attrs("teams", [
        ("prepared", "Eingerichtet"), ("supervised", "Lokal beaufsichtigt"),
        ("screen_exempt", "Von Bildschirmzeit ausgenommen"), ("microphone", "Mikrofonrecht"),
        ("camera", "Kamerarecht"), ("notifications", "Benachrichtigungsrecht"),
    ])), {"type": "markdown", "content": "Das Teams-Pilotfenster wird ausschließlich am Gerät im PIN-geschützten Elternmodus erteilt."})
    counters = rows(*(scope_key(scope) + "_" + field for scope in ("device", "screen", *sorted(device.apps))
                      for field in STAT_FIELDS))
    if counters:
        add(7, *[{"type": "statistics-graph", "title": f"{title} · {label}", "entities": counters,
                   "chart_type": "bar", "period": period, "days_to_show": days, "stat_types": ["change"]}
                  for label, period, days in (("Tage", "day", 7), ("Wochen", "week", 28), ("Monate", "month", 180))])
    add(8, group(title, rows("online", "diag", "level", "result") + attrs("diag", [
        ("percent", "Akku (%)"), ("charging", "Lädt"), ("wifi", "WLAN"), ("screen", "Display"),
        ("brightness", "Helligkeit"), ("volume", "Lautstärke"),
    ]) + attrs("device", [
        ("kiosk_locked", "Lock Task"), ("device_owner", "Device Owner"), ("accessibility", "Bedienungshilfe"),
        ("permission", "Medienzugriff"), ("snapshot_ms", "Letzte Meldung (Epoch-ms)"),
    ]) + attrs("screen", [("foreground_reliable", "Vordergrunderkennung")]) +
       attrs("result", [("revision", "Revision"), ("error", "Fehler")])),
        call("Helligkeit übernehmen", "brightness"), call("Lautstärke übernehmen", "volume"))
