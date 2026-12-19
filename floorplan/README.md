# Floorplan dashboard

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

1. Copy `www/floorplan/ground.svg` and `www/floorplan/first.svg` to `/config/www/floorplan/` on Home Assistant. You can do this with the File editor or Samba add-on.
2. In **Settings > Dashboards**, click **Add dashboard**, choose **New dashboard from scratch**, and name it "Floorplan".
3. Open the new dashboard, click the pencil, then the three-dot menu, then **Raw configuration editor**.
4. Replace everything with the contents of `dashboard.yaml` and save.

## Changing it

Don't hand-edit `dashboard.yaml`. Edit `rooms.py` instead, then run:

```sh
python3 floorplan/build.py
```

In `rooms.py`:

- **Moving a room or marker:** coordinates are in pixels on the architect's drawing (rendered at 110 dpi).
- **Changing devices:** each room lists its `lights`, `fans`, `switches`, `sensors`, `cameras`, `covers`, `climate` and `media` entities.
- **Images not updating:** if you change the SVGs, bump `IMG_VERSION` in `build.py` so browsers stop showing the cached images.
