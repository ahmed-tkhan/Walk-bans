// One factory file or the 3D model, as base64, in parts: one answer may not be larger than 8 MB.
// The IPC-D-356A netlist is only right after the board was saved and opened again.
const Make = eda.pcb_ManufactureData, makers = {
  gerber: () => Make.getGerberFile("gerber", false, "mm", { integerNumber: 4, decimalNumber: 5 }, { metallicDrillingInformation: true, nonMetallicDrillingInformation: true, drillTable: true, flyingProbeTestingFile: true }),
  netlist: () => Make.getIpcD356AFile("netlist"),
  bom: () => Make.getBomFile("bom", "csv"),
  positions: () => Make.getPickAndPlaceFile("pnp", "csv", "mm"),
  model: () => Make.get3DFile("model", "step", ["Component Model"], "Outfit", true),
};
if (ARGS.at === 0) {
  const file = await makers[ARGS.file]();
  if (!file) throw new Error("EasyEDA returned no " + ARGS.file);
  globalThis.boardExport = new Uint8Array(await file.arrayBuffer());
}
const bytes = globalThis.boardExport, part = bytes.subarray(ARGS.at, ARGS.at + 4e6);
if (ARGS.at + part.length >= bytes.length) delete globalThis.boardExport;
let text = "";
for (let i = 0; i < part.length; i += 32768) text += String.fromCharCode(...part.subarray(i, i + 32768));
return [bytes.length, btoa(text)];
