# BIM layer

Parametric IFC4 model of the American Bungalow, generated from the same geometry
as the web app (app.js). Zero dependencies, hand-rolled IFC4 SPF emitter.

## Files
- gen_ifc.py: generator. Usage: python3 gen_ifc.py [pitch_deg] [out.ifc]
- parameters.json: extracted parameter schema (single source of truth)
- cost_model.py: quantity-driven cost scenarios (PLACEHOLDER prices until factory quotes)
- american_bungalow_22.ifc / _40.ifc: generated models (auto-committed by CI)

## Model contents
Project > Site > Building > 2 storeys. Typed walls with gable triangles,
load-bearing stair core walls, platta pa mark, intermediate floor slab, two roof
planes with correct normals, veranda (deck, roof, 4 columns), 17-step stair,
windows and door as IfcWindow/IfcDoor, IfcSpace rooms for the barnfamilj plan.

The gable window appears automatically when pitch >= ~30 deg (ridge >= 8.3 m).

## Verified against the app
Roof area 87.4 m2 at 22 deg and 105.7 m2 at 40 deg matches the app's own cards.

## Cost scenarios (kr, placeholders)
LOW 1,875,600 / MID 2,427,200 / HIGH 3,018,800 total landed.
Per m2 BOA (110 m2): 17,050 / 22,065 / 27,443.
Ex-works line is 60-70% of total and MUST be replaced with factory actuals.

## Roadmap
1. Fixed eave height options (derive pitch from eave set)
2. Interior walls per plan variant (three target groups)
3. Layered material assemblies from factory documentation (BBR, snow/wind loads)
4. Plot layer: detaljplan siting constraints, strandskydd, VA distance
