// Replace all pours by ARGS.areas, first one on top, and fill them.
const Pour = eda.pcb_PrimitivePour, old = await Pour.getAll();
if (old.length) await Pour.delete(old.map((p) => p.getState_PrimitiveId()));
for (const [i, [name, net, layer, points]] of ARGS.areas.entries()) {
  const [first, ...rest] = [...points, points[0]].map(([x, y]) => [x * MM, y * MM]);
  if (!(await Pour.create(net, layer, eda.pcb_MathPolygon.createPolygon([...first, "L", ...rest.flat()]), "solid", false, name, i, 8, false))) throw new Error("EasyEDA refused the pour " + name);
}
return (await Pour.rebuildAllCopperRegions()).length;
