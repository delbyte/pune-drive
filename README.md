# Drive Pune

Ride a scooter around a 3D map of the whole city of Pune, in the browser, on a phone or a computer.

- About 523,000 building footprints, the street network and shop names, from Overture Maps and OpenStreetMap
- Terrain at true 1:1 height
- Trees placed from satellite greenness, with a species mix based on Pune's tree census
- Traffic, pedestrians, flyovers, and you can get off and walk

Building footprints, positions and most heights are real data. The facades are not photographs: they are modelled styles, chosen by area (old Peths, Camp, Deccan, the newer suburbs) from street photos of each.

## Run it

```
npm install
npm run dev
```

`npm run build` writes a static site to `dist/`.

Settings, all optional:

- `VITE_ARCGIS_KEY`: an ArcGIS API key for the close-up satellite imagery. Without it the app uses Esri's public World Imagery endpoint. Check Esri's terms for your use.
- `VITE_TILES`: a different imagery tile URL template with `{z}`, `{y}` and `{x}`.

URL options: `?at=18.5135,73.8330` starts at a place, `?q=low|mid|high` sets the detail level, `?mute` turns sound off.

## Controls

| | Computer | Phone |
|---|---|---|
| Ride | WASD or arrow keys | Stick, Go, Brake |
| Look | Drag | Drag |

The buttons at the top right get you off the scooter, change the camera, put you back on the road and open the list of places.

## Rebuild the map data

`tools/` holds the Python and Blender scripts that made everything in `public/`. `common.py` sets the area, `rasters.py` prepares heights, terrain and greenness, and `bake.py <data folder> public` writes the map tiles. `trees3d.py` and `pack_trees3d.py` turn plant scans into the close-up trees, `cars.py` builds the cars, `facades.py` renders the building fronts and shops. `phone_textures.py` makes the lighter textures phones load. The source data is not in this repository.

## Credits and licences

The code is MIT. Map data in `public/c` derives from OpenStreetMap and Overture and is under the ODbL 1.0. The full list is in [public/credits.txt](public/credits.txt).

## Going anywhere

Tap the minimap or the pin button (M on a keyboard), tap the street map to drop a pin, then "Ride here". You start on the nearest clear road.
