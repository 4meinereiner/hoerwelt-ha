"""Responsive Hörwelt dashboard export; optional frontend custom cards."""

import json

from .entities import scope_key
from .runtime import NOTICES

VIEWS = (
    ("Übersicht", "h1-1", "mdi:home-outline"),
    ("Zeitverwaltung", "h1-2", "mdi:clock-outline"),
    ("Durchsagen", "h1-5", "mdi:bullhorn-outline"),
    ("Statistik", "h1-8", "mdi:chart-donut"),
    ("Apps", "h1-6", "mdi:apps"),
    ("System", "h1-9", "mdi:cog-outline"),
)
SYNC = "hoerwelt-statistik"


def section(view, cards, wide=False):
    cards = [dict(card, grid_options={"columns": "full"}) for card in cards if card]
    if cards:
        view["sections"].append({"type": "grid", "column_span": 2 if wide else 1, "cards": cards})


def heading(title, icon="mdi:cellphone"):
    return {"type": "heading", "heading": title, "icon": icon}


def group(title, rows):
    return {"type": "entities", "title": title, "show_header_toggle": False, "entities": rows}


def button(label, device, operation, *, icon=None, confirm=None, **data):
    action = {"action": "perform-action", "perform_action": "hoerwelt.manage",
              "data": {"device": device.entry.entry_id, "operation": operation, **data}}
    if confirm:
        action["confirmation"] = {"text": confirm}
    card = {"type": "button", "show_icon": bool(icon), "name": label, "tap_action": action,
            "hold_action": {"action": "none"}}
    if icon:
        card["icon"] = icon
    return card


def buttons(*cards):
    return {"type": "grid", "columns": 2, "square": False, "cards": list(cards)}


def input_card(entity, device, custom, quick=None, targets=None):
    if not entity:
        return None
    data = {"device": device.entry.entry_id, "operation": "speak", "text": "{{ value }}"}
    if targets:
        data["targets"] = targets
    label = "Durchsage" if quick is None else f"Schnelltext {quick}"
    if custom:
        return {"type": "custom:super-text-input", "entity": entity,
                "placeholder": label + " eingeben …", "hide_label": True, "update_mode": "blur",
                "buttons": [{"id": "send", "icon": "mdi:send", "position": "end",
                             "tap_action": {"action": "call-service", "service": "hoerwelt.manage", "data": data}}]}
    args = {"quick": quick} if quick is not None else {}
    if targets:
        args["targets"] = targets
    return {"type": "vertical-stack", "cards": [
        group(label, [entity]), button(label + " senden", device, "speak", icon="mdi:send", **args)]}


def stat_card(title, entries, custom, *, pie=False, stacked=False):
    if not entries:
        return None
    if not custom:
        return {"type": "statistics-graph", "title": title + " (Sekunden)", "entities": [
            {"entity": entity, "name": name} for entity, name in entries],
            "chart_type": "bar", "period": "day", "days_to_show": 7, "stat_types": ["change"]}
    card = {"type": "custom:statistics-graph-chart-card", "card_header": title,
            "chart_mode": "pie" if pie else "timeline", "sync_group": SYNC,
            "show_date_picker": False, "data_source": "statistics", "hours_to_show": 168,
            "group_by": "date", "auto_scale_points": True, "height": 240,
            "show_tooltip_total": pie, "entities": [
                {"entity": entity, "name": name, "aggregate_func": "change",
                 "value_transform": "return x == null ? null : x / 60;",
                 "unit": "min", "decimals": 1, "show_state": False,
                 **({} if pie else {"graph_type": "bar"})} for entity, name in entries]}
    if pie:
        card.update(pie_style="donut", pie_spacing=3, pie_label_format="both")
    else:
        card["stacked"] = stacked
    return card


def render(devices, custom_cards=True):
    views = {title: {"title": title, "path": path, "icon": icon, "type": "sections",
                     "max_columns": 2, "sections": []} for title, path, icon in VIEWS}
    intro = {"type": "markdown", "content": (
        "App-Verteilung nach **Kategorie beim Export**; Kategorieänderungen sind historisch nicht "
        "rekonstruierbar. Parallele Hör-Apps können sich zeitlich überschneiden. "
        "Gerätebudgets und App-Zähler werden nicht zusammengerechnet. "
        "Fehlende Statistikdaten sind keine nachgewiesene Nullnutzung.")}
    if custom_cards:
        section(views["Statistik"], [{"type": "custom:statistics-graph-chart-controller",
            "card_header": "Zeitraum", "sync_group": SYNC,
            "date_picker_modes": ["day", "week", "month", "year", "last_7d", "last_30d"],
            "date_picker_default_mode": "last_7d"}, intro], wide=True)
    else:
        section(views["Statistik"], [intro, {"type": "markdown", "content":
            "Native Alternative: 7-Tage-Statistik in Sekunden; historische Zähler bleiben unverändert."}], wide=True)
    for device in devices:
        add_device(views, device, custom_cards)
    if len(devices) >= 2:
        first = devices[0]
        all_ids = [device.entry.entry_id for device in devices]
        message = first.entities.get("message")
        section(views["Durchsagen"], [heading("Alle Geräte", "mdi:bullhorn"),
            input_card(message.entity_id if message else None, first, custom_cards, targets=all_ids),
            button("Alle Durchsagen stoppen", first, "stop", icon="mdi:stop", targets=all_ids)], wide=True)
    return {"title": "Hörwelt Elternzentrale", "views": list(views.values())}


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


def add_device(views, device, custom_cards):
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
        section(views[view], [heading(title), *cards])

    def call(label, op, **data):
        return button(label, device, op, **data)

    def scope_rows(scope):
        key = scope_key(scope)
        return attrs(key, [
            ("remaining_minutes_display", "Restzeit"), ("active_base_minutes", "Tageslimit (Min.)"),
            ("used_minutes", "Verbraucht (Min.)"), ("bonus_minutes", "Bonus (Min.)"),
            ("grant_minutes", "Zusatzfreigabe (Min.)"), ("blocked", "Manuell gesperrt"),
            ("combined_block_reasons" if scope in device.apps else "block_reasons", "Sperrgründe"),
        ])

    def limit_row(scope, name):
        entity = id_of(scope_key(scope) + "_live_limit")
        return [{"entity": entity, "name": name}] if entity else []

    def budget_rows(scope, label):
        return attrs(scope, [("remaining_minutes_display", label + " · übrig"),
                             ("active_base_minutes", label + " · heute (Min.)")]) + (
            limit_row(scope, label + " · Standardlimit") +
            attrs(scope, [("blocked", label + " · manuelle Sperre")]))

    title = device.entry.title
    player = device.player.entity_id if device.player else None
    online = id_of(scope_key("online"))
    overview = [
        group("Zeiten und Status", ([online] if online else []) + attrs("diag", [("percent", "Akku (%)")]) +
              budget_rows("device", "Hörzeit") + budget_rows("screen", "Bildschirmzeit")),
        buttons(call("+15 Min. Hören", "quick_bonus", budget="device", icon="mdi:headphones",
                     confirm="15 Minuten Hörzeit für dieses Gerät hinzufügen?"),
                call("+15 Min. Bildschirm", "quick_bonus", budget="screen", icon="mdi:monitor",
                     confirm="15 Minuten Bildschirmzeit für dieses Gerät hinzufügen?")),
        buttons(call("Beide Budgets sperren", "block_budgets", icon="mdi:lock",
                     confirm="Beide Zeitbudgets dieses Geräts sperren? Ausgenommene Apps bleiben ausgenommen."),
                call("Manuelle Budgetsperre aufheben", "unblock_budgets", icon="mdi:lock-open-outline",
                     confirm="Nur die manuelle Sperre der beiden Zeitbudgets aufheben? App-Sperren, Zeitlimits und Wochenpläne bleiben wirksam.")),
        active_apps_card(rows(*(scope_key(scope) for scope in sorted(device.apps))), online),
    ]
    if player:
        overview.append({"type": "media-control", "entity": player})
    overview.append(input_card(id_of("message"), device, custom_cards))
    add("Übersicht", *overview)
    add("Zeitverwaltung", group("Zusatzzeit und erweiterte Regeln", rows("scope", "bonus", "blocked", "enabled", "result")),
        {"type": "markdown", "content": "Standardlimits direkt in Übersicht oder Apps einstellen (0 = unbegrenzt; andere Regeln gelten weiterhin). "
         "Für abweichende Zusatzzeit oder einzelne manuelle Sperren hier den Regelbereich auswählen und den Auftrag bestätigen."},
        buttons(call("Zusatzzeit vergeben", "bonus_add"), call("Manuelle Sperre übernehmen", "blocked")),
        call("Tageslimit-Hauptschalter übernehmen", "limits_enabled"))
    add("Zeitverwaltung", group(title, rows("scope", "week", "windows", "travel", "source_day", "target_day", "result") +
                 attrs("device", [("weekly_limits", "Hörbudgets Mo–So"), ("schedule", "Hörzeitfenster")]) +
                 attrs("screen", [("weekly_limits", "Bildschirmbudgets Mo–So"), ("schedule", "Bildschirmzeitfenster")])),
        {"type": "markdown", "content": "Sieben Werte Mo–So mit Komma. 0 unbegrenzt, - übernimmt das Standardlimit. "
         "Fenster z. B. 1@07:00-11:00;1@14:00-19:00. Reiseausnahme bis JJJJ-MM-TT, heute oder off."},
        call("Gerätestand laden", "week_load"), call("Tag kopieren", "week_copy"),
        call("Entwurf speichern", "week_profile"), call("Reiseausnahme übernehmen", "travel_until"),
        *(call("Plan laden von " + other.entry.title, "week_load", source=other.entry.entry_id)
          for other in device.hass.data["hoerwelt_h11"].values() if other is not device))

    notice_controls = [key for name in NOTICES for key in ("notify_" + name, "message_" + name)]
    add("Durchsagen",
        input_card(id_of("message"), device, custom_cards),
        group("Durchsage-Einstellungen", rows("announce_volume", "beep") +
              ([attr(scope_key("online"), "announcement_pairing", "Schlüssel hinterlegt")] if online else []) +
              ([{"type": "attribute", "entity": player, "attribute": "hoerwelt_announcement",
                 "name": "Letzte Durchsage"}] if player else [])),
        call("Durchsage stoppen", "stop", icon="mdi:stop"),
        heading("Schnelltexte", "mdi:message-text-outline"),
        *(input_card(id_of(f"quick_{i}"), device, custom_cards, quick=i) for i in range(1, 7)),
        group("Automatische Ansagen", rows("warn", *notice_controls)))
    app_cards = []
    for category, label in (("hearing", "Hör-Apps"), ("screen", "Bildschirm-Apps"),
                            ("other", "Ausgenommen / nicht zugeordnet")):
        app_rows = []
        for pkg, name in sorted(device.apps.items(), key=lambda item: (item[1].casefold(), item[0])):
            actual = device.get(pkg).get("category")
            classified = actual if actual in ("hearing", "screen") else "other"
            key = scope_key(pkg)
            if classified != category or not id_of(key):
                continue
            app_rows.extend([{"type": "section", "label": name}])
            app_rows.extend(attrs(key, [("remaining_minutes_display", "Nutzbare Restzeit"),
                                        ("active_base_minutes", "Limit heute (Min.)")]))
            app_rows.extend(limit_row(pkg, "Standardlimit (0 = unbegrenzt)"))
            app_rows.extend(attrs(key, [("blocked", "Manuelle App-Sperre")]))
        if app_rows:
            app_cards.append(group(label, app_rows))
    add("Apps", *app_cards,
        {"type": "markdown", "content": "Standardlimit = dauerhafter Basiswert. Wochenpläne können das heutige Limit ändern. "
         "Die nutzbare Restzeit berücksichtigt auch das jeweilige Gerätebudget. Kategoriegruppen entsprechen dem Exportzeitpunkt."},
        group("Erweiterte App-Regeln", rows("scope", "category", "bonus", "blocked", "result")),
        buttons(call("Kategorie übernehmen", "category"), call("App-Zusatzzeit vergeben", "bonus_add")),
        call("App-Sperre übernehmen", "blocked"))
    add("System", group(title, rows("teams") + attrs("teams", [
        ("prepared", "Eingerichtet"), ("supervised", "Lokal beaufsichtigt"),
        ("screen_exempt", "Von Bildschirmzeit ausgenommen"), ("microphone", "Mikrofonrecht"),
        ("camera", "Kamerarecht"), ("notifications", "Benachrichtigungsrecht"),
    ])), {"type": "markdown", "content": "Das Teams-Pilotfenster wird ausschließlich am Gerät im PIN-geschützten Elternmodus erteilt."})

    def counter(scope):
        return id_of(scope_key(scope) + "_total_used_seconds")

    stat_cards = []
    for scope, label, category in (("device", "Hörzeit", "hearing"),
                                   ("screen", "Bildschirmzeit", "screen")):
        total = counter(scope)
        if total:
            stat_cards.append(stat_card(label + " · Verlauf", [(total, label)], custom_cards))
        entries = [(entity, name) for pkg, name in sorted(device.apps.items())
                   if device.get(pkg).get("category") == category and (entity := counter(pkg))]
        if entries:
            if custom_cards:
                stat_cards.append(stat_card(label + " · App-Anteile", entries, True, pie=True))
            stat_cards.append(stat_card(label + " · Apps im Verlauf", entries, custom_cards, stacked=True))
        else:
            stat_cards.append({"type": "markdown", "content": label + ": keine aktuell zugeordneten App-Zähler im Export."})
    other = [(entity, name) for pkg, name in sorted(device.apps.items())
             if device.get(pkg).get("category") not in ("hearing", "screen") and (entity := counter(pkg))]
    if other:
        stat_cards.append(stat_card("Ausgenommen oder nicht zugeordnet · Apps", other, custom_cards))
    add("Statistik", *stat_cards)
    add("System", group(title, rows(scope_key("online"), "diag", "level", "result") + attrs("diag", [
        ("percent", "Akku (%)"), ("charging", "Lädt"), ("wifi", "WLAN"), ("screen", "Display"),
        ("brightness", "Helligkeit"), ("volume", "Lautstärke"),
    ]) + attrs("device", [
        ("kiosk_locked", "Lock Task"), ("device_owner", "Device Owner"), ("accessibility", "Bedienungshilfe"),
        ("permission", "Medienzugriff"), ("snapshot_ms", "Letzte Meldung (Epoch-ms)"),
    ]) + attrs("screen", [("foreground_reliable", "Vordergrunderkennung")]) +
       attrs("result", [("revision", "Revision"), ("error", "Fehler")])),
        call("Helligkeit übernehmen", "brightness"), call("Lautstärke übernehmen", "volume"))
