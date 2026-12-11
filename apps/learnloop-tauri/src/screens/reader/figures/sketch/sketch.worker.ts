// The sketch's dedicated Web Worker.
//
// No DOM, terminable by the Reader's watchdog. Inside the sketch compartment it
// is never loaded by URL: vite.config.mjs bundles this file into one script
// (the `virtual:sketch-worker-source` module), the Reader hands that text to
// the sandboxed, opaque-origin frame (sketch-frame.html), and the frame starts
// it from a blob, so the Worker inherits the frame's CSP (`connect-src 'none'`).
// It then answers only the narrow protocol (load, init, step, read) on the
// private port the boot gave it (sketchWorkerCore.ts). The program inside the
// engine reaches nothing of this Worker: it has no bindings at all.
import { startSketchWorker, type WorkerScopeLike } from "./sketchWorkerCore";

startSketchWorker(self as unknown as WorkerScopeLike);
