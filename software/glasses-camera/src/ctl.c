/* SPDX-License-Identifier: MIT */
#include "ctl.h"
#include <stddef.h>
#include <string.h>

enum ctl_action ctl_command(enum ctl_state state, int told, const char *cmd, const char **reply)
{
    *reply = NULL;
    if (!strcmp(cmd, "STOP")) {
        if (state == CTL_RECORDING) return ACT_STOP;
        *reply = "SAVED";
    } else if (!strcmp(cmd, "START")) {
        if (state == CTL_READY) return ACT_START;
        if (state == CTL_RECORDING && told) *reply = "REC";
    } else if (!strcmp(cmd, "OFF")) {
        if (state != CTL_SAFE) return ACT_OFF;
        *reply = "SAFE";
    }
    return ACT_NONE;
}

int ctl_stat_due(int64_t now, int64_t last_stat, int64_t writer_beat)
{
    return now - last_stat >= STAT_US && now - writer_beat < STALL_US;
}
