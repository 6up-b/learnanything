/// <reference types="vite/client" />

/** The sketch compartment: the sketch Worker bundled into one script (vite.config.mjs). */
declare module "virtual:sketch-worker-source" {
  const source: string;
  export default source;
}
