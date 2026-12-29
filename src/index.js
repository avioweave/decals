// AvioWeave Decals: reusable ground details for three.js.
export { CATEGORIES, fetchCatalog, loadCatalog, parsePath, ringArea, validateCatalog } from './catalog.js';
export { MaterialLibrary } from './materials.js';
export { createDecalLayer, layerGeometry, refMatrix, ringsToShapes } from './decals.js';
export { createLineRuns, dashIntervals, offsetPolyline } from './lines.js';
export { asphaltTexture, ironNormalTexture, wearTexture } from './textures.js';
export const VERSION = '0.1.0';
