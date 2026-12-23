// Screw holes, areas without copper or parts, test pads and fiducials. Replaces the old ones.
const Pad = eda.pcb_PrimitivePad, Region = eda.pcb_PrimitiveRegion, shape = (s) => eda.pcb_MathPolygon.createPolygon(s), id = (p) => p.getState_PrimitiveId();
const circle = ([x, y], r) => shape(["CIRCLE", x * MM, y * MM, r * MM]), box = ([x0, y0, x1, y1]) => shape(["R", x0 * MM, y1 * MM, (x1 - x0) * MM, (y1 - y0) * MM, 0, 0]);
const TOP = 1, ALL = 12, NOTHING = [2, 5, 6, 7, 8], NO_COPPER = [5, 6, 7], NO_TRACKS = [5];
const pads = (await Pad.getAll()).filter((p) => /^(H|TP|FID)\d+$/.test(p.getState_PadNumber())), regions = await Region.getAll();
if (pads.length) await Pad.delete(pads.map(id));
if (regions.length) await Region.delete(regions.map(id));
const made = [], dot = (d) => ["ELLIPSE", d * MM, d * MM];
for (const [i, at] of ARGS.holes.entries()) {
  made.push(await Pad.create(ALL, "H" + (i + 1), at[0] * MM, at[1] * MM, 0, dot(ARGS.hole), "", ["ROUND", ARGS.hole * MM], 0, 0, 0, false, 0));
  made.push(await Region.create(ALL, circle(at, 3), NOTHING, "Screw head H" + (i + 1), 4));
}
made.push(await Region.create(ALL, box(ARGS.antenna), NOTHING, "Pi antenna", 4));
for (const [name, layer, area] of ARGS.no_tracks) made.push(await Region.create(layer, box(area), NO_TRACKS, name, 4));
for (const [name, net, x, y] of ARGS.test) made.push(await Pad.create(TOP, name, x * MM, y * MM, 0, dot(ARGS.test_pad), net, null, 0, 0, 0, false, 1));
for (const [i, at] of ARGS.fiducials.entries()) {
  made.push(await Pad.create(TOP, "FID" + (i + 1), at[0] * MM, at[1] * MM, 0, dot(1), "", null, 0, 0, 0, false, 2, undefined, { topSolderMask: 0.5 * MM, bottomSolderMask: 0, topPasteMask: -1000, bottomPasteMask: -1000 }));
  made.push(await Region.create(TOP, circle(at, 1.1), NO_COPPER, "Fiducial " + (i + 1), 4));
}
if (!made.every(Boolean)) throw new Error("EasyEDA refused a hole, pad or area");
return made.length;
