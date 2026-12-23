/* What to do with the controller's commands, which it repeats until answered,
 * and when a STAT line is due. No I/O here, so that the PC tests can run it. */
#ifndef CTL_H
#define CTL_H
#include <stdint.h>

#define STAT_US 5000000LL
#define STALL_US 12000000LL    /* writer silent this long: no more STAT, the controller cuts power */

enum ctl_state { CTL_RECORDING, CTL_READY, CTL_SAFE };
enum ctl_action { ACT_NONE, ACT_STOP, ACT_START, ACT_OFF };

/* told: REC has been sent for this clip. *reply is a line to send now, or NULL. */
enum ctl_action ctl_command(enum ctl_state state, int told, const char *cmd, const char **reply);
int ctl_stat_due(int64_t now, int64_t last_stat, int64_t writer_beat);
#endif
