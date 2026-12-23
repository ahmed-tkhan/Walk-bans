// Bring the board's tab to the front. With ARGS.fresh, close it first, so everything is read back from the saved project.
const board = (await eda.dmt_Board.getAllBoardsInfo()).find((b) => b.name === ARGS.board);
if (!board) throw new Error("this project has no board called " + ARGS.board);
const id = board.pcb.uuid, here = await eda.dmt_SelectControl.getCurrentDocumentInfo(), pause = () => new Promise((done) => setTimeout(done, 1500));
if (ARGS.fresh && here && here.uuid === id) { await eda.dmt_EditorControl.closeDocument(here.tabId); await pause(); }
if (ARGS.fresh || !here || here.uuid !== id) {
  await eda.dmt_EditorControl.waitForDocumentReady(await eda.dmt_EditorControl.openDocument(id));
  await pause();
}
if ((await eda.dmt_SelectControl.getCurrentDocumentInfo()).uuid !== id) throw new Error("the board's tab did not open");
return true;
