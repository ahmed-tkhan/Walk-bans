// Save, and wait until the project folder on disk is up to date.
const saved = await eda.pcb_Document.save();
const disk = await eda.sch_SourceDocument.waitForPersistReady({ projectId: ARGS.project, timeoutMs: 60000 });
if (!saved || !disk.ok) throw new Error("not saved: " + (disk.error || "EasyEDA refused"));
return true;
