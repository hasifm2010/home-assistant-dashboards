#!/usr/bin/env python3
"""Build the floorplan dashboard from rooms.py.

Writes:
  www/floorplan/ground.svg, www/floorplan/first.svg   -> standalone copies of the floor images
  dashboard.yaml                                      -> paste into the dashboard's raw config editor
                                                         (the images are embedded in it)

Run: python3 floorplan/build.py
"""
import os
import base64
import json
import yaml

from names import NAMES
from rooms import FLOORS, ROOMS, MARKERS

HERE = os.path.dirname(os.path.abspath(__file__))

STYLE = {
    "bg": "#0e1218",
    "room": "#1a202b",
    "minor": "#151a22",
    "wall": "#56617a",
    "outdoor": "#16241c",
    "outdoor_edge": "#3f7a55",
    "water": "#13263a",
    "water_edge": "#3a74b0",
    "label": "#7d889c",
}


def pct(v, origin, size):
    return round((v - origin) / size * 100, 2)


# ---------------------------------------------------------------- SVG
def svg_for(floor_key):
    fx, fy, fw, fh = FLOORS[floor_key]["crop"]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fw} {fh}" width="{fw * 2}" height="{fh * 2}">',
        f'<rect width="{fw}" height="{fh}" rx="18" fill="{STYLE["bg"]}"/>',
        '<defs><pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<line x1="0" y1="0" x2="0" y2="8" stroke="{STYLE["wall"]}" stroke-width="1" opacity="0.35"/></pattern></defs>',
    ]
    rooms = [r for r in ROOMS if r["floor"] == floor_key]
    order = {"outdoor": 0, "water": 0, "void": 1, "indoor": 2}
    for r in sorted(rooms, key=lambda r: order[r.get("kind", "indoor")]):
        kind = r.get("kind", "indoor")
        if kind == "outdoor":
            fill, stroke, sw, dash = STYLE["outdoor"], STYLE["outdoor_edge"], 2, ' stroke-dasharray="6 5"'
        elif kind == "water":
            fill, stroke, sw, dash = STYLE["water"], STYLE["water_edge"], 2, ' stroke-dasharray="6 5"'
        elif kind == "void":
            fill, stroke, sw, dash = "url(#hatch)", STYLE["wall"], 2, ' stroke-dasharray="4 4"'
        else:
            fill = STYLE["minor"] if r.get("minor") else STYLE["room"]
            stroke, sw, dash = STYLE["wall"], 5, ""
        if "poly" in r:
            pts = " ".join(f"{x - fx},{y - fy}" for x, y in r["poly"])
            out.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash} stroke-linejoin="round"/>')
        else:
            x1, y1, x2, y2 = r["rect"]
            out.append(
                f'<rect x="{x1 - fx}" y="{y1 - fy}" width="{x2 - x1}" height="{y2 - y1}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash} stroke-linejoin="round"/>'
            )
        # Rooms without a room card get their label drawn into the image.
        if r.get("minor") and r["name"]:
            x1, y1, x2, y2 = r["rect"]
            out.append(
                f'<text x="{(x1 + x2) / 2 - fx}" y="{(y1 + y2) / 2 - fy + 4}" text-anchor="middle" '
                f'font-family="Inter,Roboto,Helvetica,Arial,sans-serif" font-size="11" fill="{STYLE["label"]}">{r["name"]}</text>'
            )
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------- YAML
# The user's glass themes draw a blurred ha-card::before layer; floorplan overlays must not have it.
NOGLASS = "ha-card::before, ha-card::after { display: none !important; }"

ROOM_TEMPLATE = {
    "extra_styles": NOGLASS,
    "show_icon": False,
    "show_state": False,
    "show_name": True,
    "show_label": True,
    "label": (
        "[[[\n"
        "  const on = variables.lights.filter(e => states[e] && states[e].state === 'on').length;\n"
        "  const ts = variables.temp && states[variables.temp];\n"
        "  const t = ts && !isNaN(parseFloat(ts.state)) ? `${parseFloat(ts.state).toFixed(0)}°` : '';\n"
        "  const bulb = on ? `<ha-icon icon=\"mdi:lightbulb-on\" style=\"--mdc-icon-size:13px;color:#ffc66d\"></ha-icon>${on}` : '';\n"
        "  return [t, bulb].filter(Boolean).join(' &nbsp;');\n"
        "]]]"
    ),
    "styles": {
        "card": [
            {"height": "100%"},
            {"width": "100%"},
            {"padding": "2px"},
            {"border-radius": "4px"},
            {"border": "none"},
            {"box-shadow": "[[[ return variables.lights.some(e => states[e] && states[e].state === 'on') ? 'inset 0 0 28px rgba(255,190,90,0.55)' : 'none' ]]]"},
            {"background": "[[[ return variables.lights.some(e => states[e] && states[e].state === 'on') ? 'rgba(255,190,90,0.20)' : 'rgba(255,255,255,0.0)' ]]]"},
            {"transition": "background 0.4s, box-shadow 0.4s"},
        ],
        "grid": [
            {"grid-template-areas": '"n" "l"'},
            {"grid-template-rows": "min-content min-content"},
            {"grid-template-columns": "100%"},
            {"align-content": "center"},
        ],
        "name": [
            {"font-size": "11px"},
            {"font-weight": "600"},
            {"color": "#ffffff"},
            {"text-shadow": "0 1px 3px rgba(0,0,0,0.9), 0 0 8px rgba(0,0,0,0.6)"},
            {"white-space": "normal"},
            {"overflow": "visible"},
            {"text-overflow": "clip"},
            {"line-height": "1.15"},
        ],
        "label": [
            {"font-size": "11px"},
            {"color": "#e8ecf2"},
            {"margin-top": "2px"},
            {"text-shadow": "0 1px 3px rgba(0,0,0,0.9)"},
        ],
    },
    "variables": {"lights": [], "temp": None},
}


def room_card(r):
    fx, fy, fw, fh = FLOORS[r["floor"]]["crop"]
    x1, y1, x2, y2 = r["rect"]
    lights = r.get("lights", [])
    card = {
        "type": "custom:button-card",
        "template": "fp_room",
        "name": r["name"],
        "variables": {"lights": lights, "temp": r.get("temp")},
        "tap_action": {"action": "navigate", "navigation_path": f"room-{r['id']}"},
        "style": {
            "left": f"{pct(x1, fx, fw)}%",
            "top": f"{pct(y1, fy, fh)}%",
            "width": f"{round((x2 - x1) / fw * 100, 2)}%",
            # button-card forces max-width: fit-content on itself; min-width wins over it.
            "min-width": f"{round((x2 - x1) / fw * 100, 2)}%",
            "height": f"{round((y2 - y1) / fh * 100, 2)}%",
            "transform": "none",
        },
    }
    if r.get("vertical"):
        # Narrow, tall rooms read better with the name running up the room.
        card["styles"] = {"name": [{"writing-mode": "vertical-rl"}, {"transform": "rotate(180deg)"},
                                   {"justify-self": "center"}]}
    if lights:
        card["hold_action"] = {
            "action": "perform-action",
            "perform_action": "homeassistant.turn_off",
            "target": {"entity_id": lights},
            "confirmation": {"text": f"Turn off all lights in {r['name']}?"},
        }
    return card


def marker(floor_key, entity, x, y, icon):
    fx, fy, fw, fh = FLOORS[floor_key]["crop"]
    m = {
        "type": "state-icon",
        "entity": entity,
        "tap_action": {"action": "more-info"},
        "style": {
            "left": f"{pct(x, fx, fw)}%",
            "top": f"{pct(y, fy, fh)}%",
            # state-icon renders a 40px badge; shrink it so it doesn't cover the rooms.
            "transform": "translate(-50%, -50%) scale(0.6)",
            "padding": "0",
            "background": "rgba(14,18,24,0.85)",
            "border-radius": "50%",
        },
    }
    if icon:
        m["icon"] = icon
    return m


def floor_card(floor_key):
    rooms = [r for r in ROOMS if r["floor"] == floor_key and not r.get("minor")]
    elements = [room_card(r) for r in rooms]
    elements += [marker(*m) for m in MARKERS if m[0] == floor_key]
    return {
        "type": "picture-elements",
        # The SVG is embedded so the dashboard works without copying files to /config/www.
        "image": "data:image/svg+xml;base64," + base64.b64encode(svg_for(floor_key).encode()).decode(),
        "elements": elements,
        "grid_options": {"columns": "full"},
    }


def tile(entity, **extra):
    t = {"type": "tile", "entity": entity}
    if entity in NAMES:
        t["name"] = NAMES[entity]
    t.update(extra)
    return t


# ---------------------------------------------------------------- room close-ups
ROOMS_3D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "3d", "rooms")
BLANK_4x3 = "data:image/svg+xml;base64," + base64.b64encode(
    b"<svg xmlns='http://www.w3.org/2000/svg' width='960' height='720'/>").decode()


def is_presence(e):
    return e.startswith("binary_sensor.") and any(k in e for k in ("presence", "motion", "occupancy", "person"))


def _bilinear(quad, u, v):
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = quad
    top = (ax + (bx - ax) * u, ay + (by - ay) * u)
    bot = (dx + (cx - dx) * u, dy + (cy - dy) * u)
    return round(top[0] + (bot[0] - top[0]) * v, 2), round(top[1] + (bot[1] - top[1]) * v, 2)


def _slots(n, quad):
    """n evenly spread (u, v) spots on the room floor, centre-most first."""
    if n == 0:
        return []
    w = abs(quad[1][0] - quad[0][0]) + 1e-6
    h = abs(quad[3][1] - quad[0][1]) + 1e-6
    cols = max(1, min(n, round((n * w / h) ** 0.5)))
    rows = -(-n // cols)
    spots = []
    for i in range(n):
        rr, cc = divmod(i, cols)
        in_row = min(cols, n - rr * cols)
        u = 0.1 + 0.8 * ((cc + 0.5) / in_row)
        v = 0.12 + 0.76 * ((rr + 0.5) / rows)
        spots.append((u, v))
    return sorted(spots, key=lambda p: (p[0] - 0.5) ** 2 + (p[1] - 0.5) ** 2)


def device_button(entity, x, y, kind):
    on_color = {"light": "#ffc66d", "fan": "#7fe3ff", "presence": "#c69bff"}[kind]
    glow = {"light": "255,190,90", "fan": "90,210,255", "presence": "170,100,255"}[kind]
    on = "entity && ['on','detected','home'].includes(entity.state)"
    b = {
        "type": "custom:button-card",
        "extra_styles": NOGLASS,
        "entity": entity,
        "name": NAMES.get(entity, entity.split(".")[1].replace("_", " ")),
        "show_name": True, "show_state": False,
        "tap_action": {"action": "more-info"} if kind == "presence" else {"action": "toggle"},
        "hold_action": {"action": "more-info"},
        "style": {"left": f"{x}%", "top": f"{y}%", "width": "74px", "min-width": "74px",
                  "transform": "translate(-50%, -30%)"},
        "styles": {
            "card": [{"background": "none"}, {"border": "none"}, {"box-shadow": "none"}, {"padding": "0"},
                     {"backdrop-filter": "none"}, {"-webkit-backdrop-filter": "none"}, {"overflow": "visible"}],
            "img_cell": [{"width": "38px"}, {"height": "38px"}, {"border-radius": "50%"}, {"justify-self": "center"},
                         {"background": f"[[[ return {on} ? 'rgba({glow},0.28)' : 'rgba(10,18,28,0.78)' ]]]"},
                         {"box-shadow": f"[[[ return {on} ? '0 0 18px 6px rgba({glow},0.65)' : '0 0 0 1px rgba(255,255,255,0.25)' ]]]"},
                         {"transition": "all 0.4s"}],
            "icon": [{"width": "22px"},
                     {"color": f"[[[ return {on} ? '{on_color}' : 'rgba(255,255,255,0.75)' ]]]"}],
            "name": [{"font-size": "9px"}, {"line-height": "1.1"}, {"color": "#ffffff"}, {"white-space": "normal"},
                     {"margin-top": "3px"}, {"text-shadow": "0 1px 3px #000, 0 0 6px #000"}],
        },
    }
    if kind == "fan":
        b["state"] = [{"value": "on", "spin": True}]
    if kind == "presence":
        b["icon"] = "[[[ return %s ? 'mdi:account' : 'mdi:motion-sensor' ]]]" % on
    return b


def floor_icon(entity, x, y, kind, icon=None, **extra):
    """A bare icon on the floor render (no badge), lit up when active."""
    colors = {"light": ("#ffd24d", "255,200,80"), "fan": ("#5ad6e6", "90,214,230"),
              "presence": ("#5ad6c0", "90,214,192"), "door": ("#6fb6ff", "111,182,255"),
              "camera": ("#6fb6ff", "111,182,255"), "lock": ("#5fd38a", "95,211,138")}
    col, glow = colors[kind]
    on = {"door": "entity && entity.state === 'on'", "lock": "entity && entity.state !== 'locked'",
          "camera": "false"}.get(kind, "entity && ['on','detected','home'].includes(entity.state)")
    always = kind in ("camera", "door", "lock")
    b = {
        "type": "custom:button-card",
        "extra_styles": NOGLASS,
        "entity": entity,
        "show_name": False, "show_state": False,
        "tap_action": {"action": "toggle"} if kind in ("light", "fan") else {"action": "more-info"},
        "hold_action": {"action": "more-info"},
        "style": {"left": f"{x}%", "top": f"{y}%", "width": "30px", "min-width": "30px",
                  "transform": "translate(-50%, -50%)"},
        "styles": {
            "card": [{"background": "none"}, {"border": "none"}, {"box-shadow": "none"}, {"padding": "0"},
                     {"backdrop-filter": "none"}, {"-webkit-backdrop-filter": "none"}, {"overflow": "visible"}],
            "icon": [{"width": "24px"},
                     {"color": f"[[[ return ({on}) ? '{col}' : '{col if always else 'rgba(235,240,245,0.78)'}' ]]]"},
                     {"filter": f"[[[ return ({on}) ? 'drop-shadow(0 0 6px rgba({glow},0.95))' : 'drop-shadow(0 1px 2px rgba(0,0,0,0.9))' ]]]"}],
        },
    }
    if icon:
        b["icon"] = icon
    if kind == "fan":
        b["state"] = [{"value": "on", "spin": True}]
    b.update(extra)
    return b


def room_card_closeup(r):
    path = os.path.join(ROOMS_3D, f"{r['id']}-lit.webp")
    if not os.path.exists(path):
        return None
    with open(path, "rb") as fh:
        lit = "data:image/webp;base64," + base64.b64encode(fh.read()).decode()
    with open(os.path.join(ROOMS_3D, f"{r['id']}.json")) as fh:
        quad = json.load(fh)
    lights = r.get("lights", [])
    any_on = "variables.lights.some(e => states[e] && states[e].state === 'on')"
    scene = {
        "type": "custom:button-card",
        "extra_styles": NOGLASS,
        "variables": {"lights": lights},
        "show_name": False, "show_icon": False, "show_state": False,
        "tap_action": {"action": "none"}, "hold_action": {"action": "none"},
        "style": {"left": "0", "top": "0", "width": "100%", "min-width": "100%", "height": "100%",
                  "transform": "none", "pointer-events": "none"},
        "styles": {"card": [
            {"height": "100%"}, {"padding": "0"}, {"border": "none"}, {"border-radius": "12px"},
            {"box-shadow": "none"}, {"backdrop-filter": "none"}, {"-webkit-backdrop-filter": "none"},
            {"background": f"url('{lit}') center / 100% 100% no-repeat, linear-gradient(160deg, #1f6f80, #0a1a26)"},
            # all lights off: the same render, darkened to a night scene
            {"filter": f"[[[ return {any_on} ? 'none' : 'brightness(0.36) saturate(0.65)' ]]]"},
            {"transition": "filter 0.7s ease"},
        ]},
    }
    fans = r.get("fans", []) + [e for e in r.get("switches", []) if e.startswith("fan.")]
    presence = [e for e in r.get("sensors", []) if is_presence(e)]
    devices = [(e, "fan") for e in fans] + [(e, "light") for e in lights]
    elements = [scene]
    for (e, kind), (u, v) in zip(devices, _slots(len(devices), quad)):
        elements.append(device_button(e, *_bilinear(quad, u, v), kind))
    for e, (u, v) in zip(presence, [(0.92, 0.1), (0.08, 0.9), (0.92, 0.9)]):
        elements.append(device_button(e, *_bilinear(quad, u, v), "presence"))
    return {"type": "picture-elements", "image": BLANK_4x3, "elements": elements,
            "grid_options": {"columns": "full"}, "card_mod": TRANSPARENT}



def room_view(r):
    sections = []
    closeup = room_card_closeup(r)
    if closeup:
        sections.append({"type": "grid", "column_span": 2, "cards": [closeup]})
    info = [r[k] for k in ("temp", "hum") if r.get(k)]
    info += r.get("climate", []) + r.get("locks", []) + r.get("covers", []) + r.get("media", []) + r.get("sensors", [])
    if info:
        sections.append({"type": "grid", "cards": [{"type": "heading", "heading": "Status"}]
                         + [tile(e, **({"features": [{"type": "cover-open-close"}]} if e.startswith("cover.") else {})) for e in info]})
    if r.get("lights"):
        sections.append({"type": "grid", "cards": [
            {"type": "heading", "heading": "Lights", "icon": "mdi:lightbulb-group"},
            *[tile(e, tap_action={"action": "toggle"}, icon_tap_action={"action": "toggle"}) for e in r["lights"]],
        ]})
    if r.get("fans") or r.get("switches"):
        sections.append({"type": "grid", "cards": [
            {"type": "heading", "heading": "Fans & plugs", "icon": "mdi:fan"},
            *[tile(e, tap_action={"action": "toggle"}, icon_tap_action={"action": "toggle"})
              for e in r.get("fans", []) + r.get("switches", [])],
        ]})
    if r.get("cameras"):
        sections.append({"type": "grid", "cards": [
            {"type": "heading", "heading": "Cameras", "icon": "mdi:cctv"},
            *[{"type": "picture-entity", "entity": c, "camera_view": "auto", "show_state": False,
               "grid_options": {"columns": 6}} for c in r["cameras"]],
        ]})
    return {
        "title": r["name"],
        "path": f"room-{r['id']}",
        "subview": True,
        "type": "sections",
        "max_columns": 3,
        "sections": sections,
    }


# ---------------------------------------------------------------- 3D view
THREE_D = os.path.join(HERE, "3d")


def load_3d(floor_key, sfx=""):
    with open(os.path.join(THREE_D, f"{floor_key}{sfx}.json")) as fh:
        proj = json.load(fh)
    imgs = {}
    for mode in ("night", "lit"):
        with open(os.path.join(THREE_D, f"{floor_key}{sfx}-{mode}.webp"), "rb") as fh:
            imgs[mode] = "data:image/webp;base64," + base64.b64encode(fh.read()).decode()
    return proj, imgs


# Night-mode look, after the "100% floorplan" style: a dark render, and each room shows
# the lights-on render, cut to the room's outline, while any of its lights is on.
ROOM_3D_TEMPLATE = {
    "template": "fp_room",
    "show_name": False,
    "label": (
        "[[[\n"
        "  const ts = variables.temp && states[variables.temp];\n"
        "  return ts && !isNaN(parseFloat(ts.state)) ? `${parseFloat(ts.state).toFixed(1)} °C` : '';\n"
        "]]]"
    ),
    "styles": {
        "card": [{"background": "none"}, {"box-shadow": "none"}, {"backdrop-filter": "none"},
                 {"-webkit-backdrop-filter": "none"}],
        "grid": [{"grid-template-areas": '"l"'}, {"grid-template-rows": "min-content"}],
        "label": [{"font-size": "12px"}, {"font-weight": "600"}, {"color": "#ffffff"},
                  {"background": "[[[ return variables.temp && states[variables.temp] ? 'rgba(40,44,52,0.72)' : 'none' ]]]"},
                  {"padding": "3px 8px"}, {"border-radius": "8px"}, {"justify-self": "center"},
                  {"text-shadow": "none"}],
    },
}


def lit_template(img):
    return {
        "extra_styles": NOGLASS,
        "show_name": False, "show_icon": False, "show_state": False, "show_label": False,
        "tap_action": {"action": "none"}, "hold_action": {"action": "none"},
        "styles": {"card": [
            {"height": "100%"}, {"width": "100%"}, {"padding": "0"}, {"border": "none"},
            {"border-radius": "0"}, {"box-shadow": "none"}, {"background": "none"},
            {"backdrop-filter": "none"}, {"-webkit-backdrop-filter": "none"},
            {"background-image": f"url('{img}')"}, {"background-size": "100% 100%"},
            {"opacity": "[[[ return variables.lights.some(e => states[e] && states[e].state === 'on') ? 1 : 0 ]]]"},
            {"transition": "opacity 0.6s ease"},
        ]},
        "variables": {"lights": []},
    }


def lit_overlay(floor_key, r, hull):
    clip = ", ".join(f"{x}% {y}%" for x, y in hull)
    return {
        "type": "custom:button-card",
        "template": f"fp_lit_{floor_key}",
        "variables": {"lights": r.get("lights", [])},
        "style": {"left": "0", "top": "0", "width": "100%", "min-width": "100%", "height": "100%",
                  "transform": "none", "pointer-events": "none"},
        "styles": {"card": [{"clip-path": f"polygon({clip})"}]},
    }


def room_card_3d(r, quad):
    """A room hotspot shaped like the room's floor in the 3D render."""
    xs, ys = [p[0] for p in quad], [p[1] for p in quad]
    left, top, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    clip = ", ".join(f"{round((x - left) / w * 100, 1)}% {round((y - top) / h * 100, 1)}%" for x, y in quad)
    narrow = h > 1.6 * w  # tall and thin in the render, whatever it is on the plan
    card = room_card(dict(r, vertical=narrow))
    r = dict(r, vertical=narrow)
    card["template"] = "fp_room3d"
    card["style"] = {"left": f"{left:.2f}%", "top": f"{top:.2f}%", "width": f"{w:.2f}%",
                     "min-width": f"{w:.2f}%", "height": f"{h:.2f}%", "transform": "none"}
    styles = card.get("styles", {})
    if r.get("vertical"):
        # narrow rooms: show just the name, and don't clip it to the room shape
        card["show_label"] = False
        styles["name"] = styles.get("name", []) + [{"letter-spacing": "0"}]
    else:
        styles["card"] = [{"clip-path": f"polygon({clip})"}]
    card["styles"] = styles
    return card


TRANSPARENT = {"style": "ha-card { background: none; border: none; box-shadow: none; backdrop-filter: none; -webkit-backdrop-filter: none; } ha-card::before, ha-card::after { display: none !important; }"}


def floor_card_3d(floor_key, sfx=""):
    proj, imgs = load_3d(floor_key, sfx)
    tpl = f"fp_lit_{floor_key}{sfx.replace('-', '_')}"
    lit_rooms = [r for r in ROOMS if r["floor"] == floor_key and r.get("lights")]
    elements = []
    for r in lit_rooms:
        ov = lit_overlay(floor_key, r, proj["hulls"][r["id"]])
        ov["template"] = tpl
        elements.append(ov)
    rooms = [r for r in ROOMS if r["floor"] == floor_key and not r.get("minor")]
    elements += [room_card_3d(r, proj["rooms"][r["id"]]) for r in rooms]
    for r in rooms:
        quad = proj["rooms"][r["id"]]
        lights = r.get("lights", [])
        fans = r.get("fans", []) + [e for e in r.get("switches", []) if e.startswith("fan.")]
        items = [("fan", e) for e in fans[:2]]
        if len(lights) <= 3:
            items += [("light", e) for e in lights]
        elif lights:
            items.append(("group", None))
        spots = _slots(len(items), quad)
        for (kind, e), (u, v) in zip(items, spots):
            x, y = _bilinear(quad, u, v)
            if kind == "group":
                any_on = "variables.lights.some(e => states[e] && states[e].state === 'on')"
                n_on = "variables.lights.filter(e => states[e] && states[e].state === 'on').length"
                g = floor_icon(lights[0], x, y, "light", icon="mdi:lightbulb-group",
                               tap_action={"action": "navigate", "navigation_path": f"room-{r['id']}"},
                               hold_action={"action": "perform-action", "perform_action": "homeassistant.turn_off",
                                            "target": {"entity_id": lights},
                                            "confirmation": {"text": f"Turn off all lights in {r['name']}?"}})
                g.pop("entity")
                g["variables"] = {"lights": lights}
                g["show_label"] = True
                g["label"] = f"[[[ const n = {n_on}; return n ? n + '/' + variables.lights.length : '' ]]]"
                g["styles"]["icon"] = [{"width": "24px"},
                    {"color": f"[[[ return {any_on} ? '#ffd24d' : 'rgba(235,240,245,0.78)' ]]]"},
                    {"filter": f"[[[ return {any_on} ? 'drop-shadow(0 0 6px rgba(255,200,80,0.95))' : 'drop-shadow(0 1px 2px rgba(0,0,0,0.9))' ]]]"}]
                g["styles"]["label"] = [{"font-size": "9px"}, {"color": "#ffd24d"}, {"text-shadow": "0 1px 2px #000"}]
                elements.append(g)
            else:
                elements.append(floor_icon(e, x, y, kind))
        for e, (u, v) in zip([e for e in r.get("sensors", []) if is_presence(e)], [(0.9, 0.12), (0.1, 0.88)]):
            elements.append(floor_icon(e, *_bilinear(quad, u, v), "presence",
                                       icon="[[[ return entity && entity.state === 'on' ? 'mdi:motion-sensor' : 'mdi:motion-sensor-off' ]]]"))
    icons = {m[1]: m[4] for m in MARKERS if m[0] == floor_key}
    for entity, x, y in proj["markers"]:
        kind = "camera" if entity.startswith("camera.") else "lock" if entity.startswith("lock.") else "door"
        elements.append(floor_icon(entity, x, y, kind, icon=icons.get(entity)))
    return {"type": "picture-elements", "image": imgs["night"], "elements": elements,
            "card_mod": TRANSPARENT}, imgs["lit"], tpl


def hex_button(icon, name, **actions):
    b = {
        "type": "custom:button-card", "icon": icon, "name": name, "show_name": True,
        "styles": {
            "card": [{"height": "86px"}, {"width": "76px"}, {"padding": "0"}, {"border": "none"},
                     {"clip-path": "polygon(25% 3%, 75% 3%, 100% 50%, 75% 97%, 25% 97%, 0 50%)"},
                     {"background": "linear-gradient(160deg, rgba(64,200,220,0.42), rgba(20,90,120,0.55))"},
                     {"margin": "0 auto"}],
            "icon": [{"width": "26px"}, {"color": "#e6fbff"}],
            "name": [{"font-size": "10px"}, {"color": "#d9f6ff"}, {"margin-top": "2px"}],
        },
    }
    b.update(actions)
    return b


def dashboard():
    all_lights = [e for r in ROOMS for e in r.get("lights", [])]
    clock = {
        "type": "custom:mushroom-template-card",
        "primary": "{{ now().strftime('%H:%M') }}",
        "secondary": "{{ now().strftime('%A, %d %B') }}",
        "icon": "mdi:clock-outline", "icon_color": "cyan", "layout": "horizontal",
        "tap_action": {"action": "none"}, "grid_options": {"columns": 6},
        "card_mod": {"style": TRANSPARENT["style"] + " .primary { font-size: 28px !important; font-weight: 300 !important; }"},
    }
    weather = {"type": "tile", "entity": "weather.forecast_home"}
    plan2d = {"title": "Plan", "path": "plan", "icon": "mdi:floor-plan", "type": "sections", "max_columns": 2,
              "sections": []}
    templates = {"fp_room": ROOM_TEMPLATE, "fp_room3d": ROOM_3D_TEMPLATE}
    floor_views = []
    for key, f in FLOORS.items():
        cards = []
        for sfx, query in (("", "(min-width: 900px)"), ("-p", "(max-width: 899px)")):
            card, lit, tpl = floor_card_3d(key, sfx)
            templates[tpl] = lit_template(lit)
            cards.append({"type": "conditional", "conditions": [{"condition": "screen", "media_query": query}],
                          "card": card})
        floor_views.append({
            "title": f["title"], "path": key, "icon": "mdi:home-floor-g" if key == "ground" else "mdi:home-floor-1",
            "type": "panel",
            "background": "radial-gradient(ellipse at 45% 60%, #173f4c 0%, #0e2430 50%, #070f16 100%) fixed",
            "cards": [{"type": "vertical-stack", "cards": cards}],
        })
        plan2d["sections"].append({"type": "grid", "cards": [
            {"type": "heading", "heading": f["title"], "heading_style": "title"}, floor_card(key)]})
    home = floor_views[0]
    views = floor_views + [plan2d] + [room_view(r) for r in ROOMS if not r.get("minor")]
    return {"title": "Floorplan", "button_card_templates": templates, "views": views}


class Dumper(yaml.SafeDumper):
    pass


def _str(dumper, data):
    style = "|" if "\n" in data else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)


Dumper.add_representer(str, _str)


def main():
    os.makedirs(os.path.join(HERE, "www", "floorplan"), exist_ok=True)
    for key in FLOORS:
        with open(os.path.join(HERE, "www", "floorplan", f"{key}.svg"), "w") as fh:
            fh.write(svg_for(key))
    with open(os.path.join(THREE_D, "plan.json"), "w") as fh:
        json.dump({"rooms": ROOMS, "floors": FLOORS, "markers": MARKERS}, fh)
    with open(os.path.join(HERE, "dashboard.yaml"), "w") as fh:
        fh.write("# Generated by build.py from rooms.py. Edit rooms.py and rebuild rather than editing this file.\n")
        yaml.dump(dashboard(), fh, Dumper=Dumper, sort_keys=False, allow_unicode=True, width=120)
    # Same config as JSON, for loading through the websocket API (lovelace/config/save).
    with open(os.path.join(HERE, "dashboard.json"), "w") as fh:
        json.dump(dashboard(), fh, separators=(",", ":"))


if __name__ == "__main__":
    main()
