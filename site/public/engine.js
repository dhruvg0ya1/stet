// The Python engine, running in the visitor's own browser. Started only when somebody asks for it.
const V = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
let ready;
async function boot(base) {
  const { loadPyodide } = await import(V + "pyodide.mjs");
  const py = await loadPyodide({ indexURL: V });
  const zip = await (await fetch(`${base}/py/stet.zip`)).arrayBuffer();
  py.unpackArchive(zip, "zip", { extractDir: "/lib/stet-src" });
  py.runPython("import sys; sys.path.insert(0, '/lib/stet-src'); import stet.browser as door");
  return py;
}
onmessage = async ({ data }) => {
  const { id, op, args, base } = data;
  const began = performance.now();
  try {
    ready ??= boot(base);
    const py = await ready;
    if (op === "boot") return postMessage({ id, ok: true, ms: performance.now() - began });
    const run = () => {
      const door = py.globals.get("door");
      return door[op](...args);
    };
    let out;
    try {
      out = run();
    } catch (e) {
      // Roots, logs and pi need SymPy. It is fetched the first time a question asks for it.
      if (!String(e).includes("sympy")) throw e;
      await py.loadPackage("sympy");
      out = run();
    }
    postMessage({ id, ok: true, out: JSON.parse(out), ms: performance.now() - began });
  } catch (e) {
    ready = op === "boot" ? undefined : ready;
    postMessage({ id, ok: false, error: String(e).split("\n").filter(Boolean).pop() });
  }
};
