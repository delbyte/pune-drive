# Drive Pune

Ride a scooter around a 3D map of the whole city of Pune, in the browser, on a phone or a computer.

- About 523,000 building footprints, the street network and shop names, from Overture Maps and OpenStreetMap
- Terrain at true 1:1 height
- Buildings at 1:1: 3 m storeys, heights calibrated against 3,038 Pune buildings with a mapped floor count
- About 490 km of road dividers, with kerbs, planting and lamps, placed wherever the map has two one-way carriageways side by side
- Compound walls and gates round societies, campuses, schools and empty plots
- 1.5 million trees and shrubs. Most come one by one from a 1 m canopy height map, each at its measured height and width; the species is a guess from its shape, its place and Pune's tree census
- Parks, lawns, playgrounds, pitches, courts, pools, parking lots and 617 km of footpaths, wherever they are mapped
- The metro: Purple, Aqua and Line 3 viaducts, 55 stations and moving trains
- Temples, mosques, churches, petrol pumps, offices, housing and shops look different, where the map says what a building is
- Traffic, pedestrians, flyovers, and you can get off and walk

Building footprints, positions and most heights are real data. The facades are not photographs: they are modelled styles, chosen by area (old Peths, Camp, Deccan, the newer suburbs) from street photos of each. Wall colours are real where a public Mapillary photo shows the building (about 12,800 of them); the others follow their society or their nearest photographed neighbours. Shop names and hoardings are invented.

Kharadi has extra work: World Trade Center, EON Free Zone, International Tech Park and Panchshil Towers have their own fronts, and 38 newer buildings that no open map has yet are traced from satellite. EON and WTC follow openly licensed street photos. The other glass fronts are plausible, not exact. Wall lines and gates are worked out from land use and building groups, so an individual gate may be in the wrong spot. Divider types follow about 420 street photos, carried along each road from the nearest one. The open data has no record of lane counts or windows, so those follow the type of road or building. For buildings without a known floor count, the height is an estimate: about 70% land within one floor.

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
| Get off, get on | F | Get off / Get on |
| Walk, run | WASD, Shift | Stick, push it all the way |

The buttons at the top right get you off the scooter, change the camera, put you back on the road and open the list of places.

## Rebuild the map data

`tools/` holds the Python and Blender scripts that made everything in `public/`. `common.py` sets the area, `rasters.py` prepares heights, terrain and greenness, and `bake.py <data folder> public` writes the map tiles. `trees3d.py` and `pack_trees3d.py` turn plant scans into the close-up trees, `cars.py` builds the cars, `plots.py` finds dividers, walls and gates, `canopy.py` and `trees.py` find the trees, `city.py` builds parks, courts, pools, paths, the metro and building uses, `landmarks.py` holds the buildings set by hand, `wallcolours.py` reads wall colours from street photos, `dividers.json` lists what each divider is made of, `signs.cjs` paints the shop boards, `facades.py` renders the building fronts and shops. `phone_textures.py` makes the lighter textures phones load. The source data is not in this repository.

## Credits and licences

The code is MIT. Map data in `public/c` derives from OpenStreetMap and Overture and is under the ODbL 1.0. The full list is in [public/credits.txt](public/credits.txt).

## Going anywhere

Tap the minimap or the pin button (M on a keyboard), tap the street map to drop a pin, then "Ride here". You start on the nearest clear road.
