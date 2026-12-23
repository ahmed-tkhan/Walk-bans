// Move the parts named in ARGS.place to [x, y, angle].
for (const c of await eda.pcb_PrimitiveComponent.getAll()) {
  const to = ARGS.place[c.getState_Designator()];
  if (to) await eda.pcb_PrimitiveComponent.modify(c.getState_PrimitiveId(), { x: to[0] * MM, y: to[1] * MM, rotation: to[2] });
}
return true;
