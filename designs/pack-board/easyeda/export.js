// One factory file, as base64. The IPC-D-356A netlist is only right after the board was saved and opened again.
const Make = eda.pcb_ManufactureData, makers = {
  gerber: () => Make.getGerberFile("gerber", false, "mm", { integerNumber: 4, decimalNumber: 5 }, { metallicDrillingInformation: true, nonMetallicDrillingInformation: true, drillTable: true, flyingProbeTestingFile: true }),
  netlist: () => Make.getIpcD356AFile("netlist"),
  bom: () => Make.getBomFile("bom", "csv"),
  positions: () => Make.getPickAndPlaceFile("pnp", "csv", "mm"),
};
const file = await makers[ARGS.file]();
if (!file) throw new Error("EasyEDA returned no " + ARGS.file);
const bytes = new Uint8Array(await file.arrayBuffer());
let text = "";
for (let i = 0; i < bytes.length; i += 32768) text += String.fromCharCode(...bytes.subarray(i, i + 32768));
return btoa(text);
