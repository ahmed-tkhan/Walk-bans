// Delete the tracks and vias listed by id, then draw the new ones, 40 at a time.
for (const [kind, ids] of [[eda.pcb_PrimitiveLine, new Set(ARGS.drop_tracks)], [eda.pcb_PrimitiveVia, new Set(ARGS.drop_vias)]]) {
  for (let tries = 0; ids.size; tries++) {                       // one call does not always delete everything
    const left = (await kind.getAllPrimitiveId()).filter((id) => ids.has(id));
    if (!left.length) break;
    if (tries === 8) throw new Error(left.length + " tracks or vias could not be deleted");
    await kind.delete(left);
    await new Promise((done) => setTimeout(done, 500));
  }
}
const jobs = [
  ...ARGS.tracks.map(([net, layer, w, x1, y1, x2, y2]) => () => eda.pcb_PrimitiveLine.create(net, layer, x1 * MM, y1 * MM, x2 * MM, y2 * MM, w * MM, false)),
  ...ARGS.vias.map(([net, x, y, d, hole]) => () => eda.pcb_PrimitiveVia.create(net, x * MM, y * MM, hole * MM, d * MM, 0, null, null, false)),
];
let made = 0;
for (let i = 0; i < jobs.length; i += 40) made += (await Promise.all(jobs.slice(i, i + 40).map((job) => job()))).filter(Boolean).length;
if (made !== jobs.length) throw new Error(`EasyEDA drew ${made} of ${jobs.length} tracks and vias`);
return made;
