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
ROOM_TEMPLATE = {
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


def room_view(r):
    sections = []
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


def load_3d(floor_key):
    with open(os.path.join(THREE_D, f"{floor_key}.json")) as fh:
        proj = json.load(fh)
    with open(os.path.join(THREE_D, f"{floor_key}.jpg"), "rb") as fh:
        img = "data:image/jpeg;base64," + base64.b64encode(fh.read()).decode()
    return proj, img


def room_card_3d(r, quad):
    """A room hotspot shaped like the room's floor in the 3D render."""
    xs, ys = [p[0] for p in quad], [p[1] for p in quad]
    left, top, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    clip = ", ".join(f"{round((x - left) / w * 100, 1)}% {round((y - top) / h * 100, 1)}%" for x, y in quad)
    card = room_card(r)
    card["style"] = {"left": f"{left:.2f}%", "top": f"{top:.2f}%", "width": f"{w:.2f}%",
                     "min-width": f"{w:.2f}%", "height": f"{h:.2f}%", "transform": "none"}
    card["styles"] = {"card": [{"clip-path": f"polygon({clip})"}], **card.get("styles", {})}
    if r.get("vertical"):
        card.pop("styles")
        card["styles"] = {"card": [{"clip-path": f"polygon({clip})"}]}
    return card


def floor_card_3d(floor_key):
    proj, img = load_3d(floor_key)
    rooms = [r for r in ROOMS if r["floor"] == floor_key and not r.get("minor")]
    elements = [room_card_3d(r, proj["rooms"][r["id"]]) for r in rooms]
    icons = {m[1]: m[4] for m in MARKERS if m[0] == floor_key}
    for entity, x, y in proj["markers"]:
        if entity.startswith("camera."):
            continue  # cameras crowd the 3D view; they're on the room pages and the Plan view
        m = marker(floor_key, entity, 0, 0, icons.get(entity))
        m["style"]["left"], m["style"]["top"] = f"{x}%", f"{y}%"
        elements.append(m)
    return {"type": "picture-elements", "image": img, "elements": elements, "grid_options": {"columns": "full"}}


def dashboard():
    home = {
        "title": "Home",
        "path": "floorplan",
        "icon": "mdi:home-modern",
        "type": "sections",
        "max_columns": 2,
        "badges": [
            {"type": "entity", "entity": "person.hasif_muthanikkat", "show_entity_picture": True},
            {"type": "entity", "entity": "person.afeefa_shirin_chevappra", "show_entity_picture": True},
            {"type": "entity", "entity": "weather.forecast_home"},
            {"type": "entity", "entity": "alarm_control_panel.alarmo", "show_name": False},
            {"type": "entity", "entity": "lock.front_door"},
        ],
        "sections": [],
    }
    plan2d = {"title": "Plan", "path": "plan", "icon": "mdi:floor-plan", "type": "sections", "max_columns": 2,
              "sections": []}
    for key, f in FLOORS.items():
        floor_lights = [e for r in ROOMS if r["floor"] == key for e in r.get("lights", [])]
        count_tpl = "{{ %s | select('is_state', 'on') | list | count }} on" % floor_lights
        header = [
            {"type": "heading", "heading": f["title"], "heading_style": "title"},
            {"type": "custom:mushroom-template-card", "primary": "Lights on", "secondary": count_tpl,
             "icon": "mdi:lightbulb-group", "icon_color": "amber", "layout": "horizontal",
             "tap_action": {"action": "none"}, "grid_options": {"columns": 12}},
        ]
        home["sections"].append({"type": "grid", "cards": header + [floor_card_3d(key)]})
        plan2d["sections"].append({"type": "grid", "cards": [header[0], floor_card(key)]})
    views = [home, plan2d] + [room_view(r) for r in ROOMS if not r.get("minor")]
    return {"title": "Floorplan", "button_card_templates": {"fp_room": ROOM_TEMPLATE}, "views": views}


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
