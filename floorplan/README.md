# Floorplan dashboard

The main **Home** view is a 3D render of each floor with the garden around it. The **Plan** view keeps the flat 2D plan.

An interactive floorplan of the villa for Home Assistant. It shows both floors side by side on a desktop, and stacked on a phone.

- The room outlines are traced from the Grid Space electrical layouts (GS053, ground and first floor).
- Each room shows its temperature and how many of its lights are on. A room glows amber while any of its lights is on.
- **Tap a room** to open its own page with every light, fan, plug, curtain, sensor and camera in that room.
- **Hold a room** to turn off all of its lights. It asks you to confirm first.
- Door sensors, the front lock, the fridge door and the cameras appear as icons at their positions on the plan. Tap an icon for its details.

## Requirements

These are all already installed through HACS on the live instance:

- [button-card](https://github.com/custom-cards/button-card)
- [Mushroom](https://github.com/piitaya/lovelace-mushroom) (used for the "Lights on" counter)

## Install

The floor images are embedded in `dashboard.yaml`, so you don't need to copy any files. The SVGs in `www/floorplan/` are only there for viewing and editing.

1. In **Settings > Dashboards**, click **Add dashboard**, choose **New dashboard from scratch**, and name it "Floorplan".
2. Open the new dashboard, click the pencil, then the three-dot menu, then **Raw configuration editor**.
3. Replace everything with the contents of `dashboard.yaml` and save.

## Changing it

Don't hand-edit `dashboard.yaml`. Edit `rooms.py` instead, then run:

```sh
python3 floorplan/build.py
```

In `rooms.py`:

- **Moving a room or marker:** coordinates are in pixels on the architect's drawing (rendered at 110 dpi).
- **Changing devices:** each room lists its `lights`, `fans`, `switches`, `sensors`, `cameras`, `covers`, `climate` and `media` entities.

## Re-rendering the 3D images

The 3D images are rendered with three.js in headless Chromium from `3d/scene.html`, using the same room layout as `rooms.py`:

```sh
python3 floorplan/build.py          # also writes 3d/plan.json
cd floorplan/3d && npm install
python3 -m http.server 8765 &
node shot.js ground 1100 1300 "&yaw=14&pitch=56"
node shot.js first 1100 1300 "&yaw=14&pitch=56"
cd .. && python3 build.py           # embeds the new images and hotspot positions
```
