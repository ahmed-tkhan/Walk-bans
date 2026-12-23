// Everything the scripts put on the board, in millimetres. Long ids belong to vias inside a footprint.
const mm = (v) => Math.round((v / MM) * 1e4) / 1e4, id = (p) => p.getState_PrimitiveId(), copper = [1, 2, 15, 16];
const middle = (t) => { const d = 0.0397 * t.getState_FontSize(), a = (t.getState_Rotation() * Math.PI) / 180; return [mm(t.getState_X() - Math.sin(a) * d), mm(t.getState_Y() + Math.cos(a) * d), t.getState_Rotation()]; };
const parts = await eda.pcb_PrimitiveComponent.getAll(), ref = new Map(parts.map((c) => [id(c), c.getState_Designator()]));
return {
  tracks: (await eda.pcb_PrimitiveLine.getAll()).filter((l) => copper.includes(l.getState_Layer())).map((l) => [id(l), l.getState_Net(), l.getState_Layer(), mm(l.getState_LineWidth()), mm(l.getState_StartX()), mm(l.getState_StartY()), mm(l.getState_EndX()), mm(l.getState_EndY())]),
  arcs: (await eda.pcb_PrimitiveArc.getAll()).filter((a) => copper.includes(a.getState_Layer())).length,
  vias: (await eda.pcb_PrimitiveVia.getAll()).filter((v) => id(v).length <= 16).map((v) => [id(v), v.getState_Net(), mm(v.getState_X()), mm(v.getState_Y()), mm(v.getState_Diameter()), mm(v.getState_HoleDiameter())]),
  pours: (await eda.pcb_PrimitivePour.getAll()).map((p) => [id(p), p.getState_PourName(), p.getState_Net(), p.getState_Layer(), p.getState_ComplexPolygon().getSource().flat().filter((v) => typeof v === "number").map(mm)]),
  parts: Object.fromEntries(parts.map((c) => [c.getState_Designator(), [mm(c.getState_X()), mm(c.getState_Y()), c.getState_Rotation(), c.getState_Layer()]])),
  marks: (await eda.pcb_PrimitivePad.getAll()).filter((p) => /^(H|TP|FID)\d+$/.test(p.getState_PadNumber())).map((p) => [p.getState_PadNumber(), p.getState_Net() || "", mm(p.getState_X()), mm(p.getState_Y())]),
  regions: (await eda.pcb_PrimitiveRegion.getAll()).map((r) => r.getState_RegionName()),
  numbers: Object.fromEntries((await eda.pcb_PrimitiveAttribute.getAll()).filter((a) => a.getState_Key() === "Designator" && a.getState_ValueVisible()).map((a) => [ref.get(a.getState_ParentPrimitiveId()), middle(a)])),
  labels: (await eda.pcb_PrimitiveString.getAll()).map((s) => [s.getState_Text(), s.getState_Layer(), ...middle(s), s.getState_FontSize()]),
};
