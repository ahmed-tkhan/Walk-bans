// EasyEDA's design rule check.
const result = await eda.pcb_Drc.checkDetailed({ includeGroups: true });
return { state: result.state, count: result.totalCount, found: result.violations.map((v) => [v.errorType, v.ruleName, v.position?.x / MM, v.position?.y / MM]) };
