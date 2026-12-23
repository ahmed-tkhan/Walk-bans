// Part numbers, labels and the rings round the screw holes. Positions are the middle of the capitals.
const Text = eda.pcb_PrimitiveString, Tag = eda.pcb_PrimitiveAttribute, Shape = eda.pcb_PrimitivePolyline, id = (p) => p.getState_PrimitiveId();
const corner = ([x, y, angle], size) => { const d = 0.0397 * size, a = (angle * Math.PI) / 180; return { x: x * MM + Math.sin(a) * d, y: y * MM - Math.cos(a) * d }; };
const TOP = 3, BOTTOM = 4, SIZE = 59, LINE = 6, MIDDLE = 5;     // text size and line width are in mil
const ref = new Map((await eda.pcb_PrimitiveComponent.getAll()).map((c) => [id(c), c.getState_Designator()]));
const tags = (await Tag.getAll()).filter((t) => t.getState_Key() === "Designator");
for (let i = 0; i < tags.length; i += 40) await Promise.all(tags.slice(i, i + 40).map((t) => {
  const at = ARGS.numbers[ref.get(t.getState_ParentPrimitiveId())];
  return Tag.modify(id(t), at ? { valueVisible: true, keyVisible: false, fontSize: SIZE, lineWidth: LINE, alignMode: MIDDLE, rotation: at[2], ...corner(at, SIZE) } : { valueVisible: false });
}));
const texts = await Text.getAll(), shapes = (await Shape.getAll()).filter((p) => [TOP, BOTTOM].includes(p.getState_Layer()));
if (texts.length) await Text.delete(texts.map(id));
if (shapes.length) await Shape.delete(shapes.map(id));
const made = [];
for (const [layer, list] of [[TOP, ARGS.labels], [BOTTOM, ARGS.below]]) {
  for (const [text, x, y, size, line, angle] of list) { const at = corner([x, y, angle], size); made.push(await Text.create(layer, at.x, at.y, text, "default", size, line, MIDDLE, angle, false, 0, false, false)); }
  for (const [x, y] of ARGS.holes) made.push(await Shape.create("", layer, eda.pcb_MathPolygon.createPolygon(["CIRCLE", x * MM, y * MM, ARGS.ring[0] * MM]), ARGS.ring[1] * MM, false));
}
if (!made.every(Boolean)) throw new Error("EasyEDA refused a label or ring");
return made.length;
