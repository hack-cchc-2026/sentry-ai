# SENTRY-AI · Santiago real-site pilot
Checklist addendum for Astra 6.3 · 19 December 2026

- [x] **Selected: Maestranza 3, Estación Central.** The
  [project committee](https://terceraetapa.redukamau.org/proyecto) lists
  Av. Ramón Subercaseaux 3060. SERVIU reported **17% physical progress on
  15 December 2026** for the five-tower development, not a current reading
  and not an individual tower figure.
  [Official progress report](https://serviumetropolitana.minvu.gob.cl/noticia/maestranza-3-obras-avanzan-y-familias-celebran-importantes-hitos-en-estacion-central/).
  The standalone informational preview is in `previews/maestranza/`.
- [ ] **Now: Google Satellite as a reference view.** Link out to the
  official view or use a compliant, attributed Maps embed after verifying
  the project footprint and the applicable billing terms. Don't use the
  imagery date or street coverage as evidence of construction progress.
  Don't export tiles, reconstruct terrain from them, or feed Google
  imagery into a texture model. [Google Maps Tile policies](https://developers.google.com/maps/documentation/tile/policies).
- [ ] **Web 3D: one bounded site area.** Keep the display radius configurable
  and separate from any capture plan. Load the surroundings in small tiles
  and stream higher detail near the viewer. Use
  [Copernicus DEM](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM)
  only as coarse context where access and terms permit. It is not a current
  survey or detailed model of the new tower. Use a dated, authorized survey,
  model or on-site photos for the real project.
- [ ] **Textures:** optional visual layer generated only from authorized
  imagery or independently created materials. Keep original evidence and
  generated visualization visibly separate. Never infer or adjust
  geometry, measurements, construction state or QA findings from textures.
- [ ] **Later: drone imagery replaces the context imagery.** No drone is
  needed to start. Add import of authorized dated JPEGs and, later, existing
  georeferenced orthomosaics (GeoTIFF) or LAS/LAZ point clouds. Record source,
  capture time and coordinate reference; use independently surveyed controls
  before enabling measurements. Process restricted originals privately.
  The app imports data; it does not plan or control drone flights.
  [DGAC drone guidance](https://www.dgac.gob.cl/drones).
- [ ] **Mixed reality acceptance:** on a real phone, align the approved model
  to physical reference markers; show the translucent approved outline and
  signed offset; compare against a tape or laser reading. Reject missing
  scale or uncertain registration. No live AR or site accuracy verified yet.

Keep this as an independent preview. Torre A and its already-shared public
QRs remain unchanged until the real-site inputs and preview are verified.
