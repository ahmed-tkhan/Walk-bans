#include "../src/ctl.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static enum ctl_state state = CTL_RECORDING;
static int closes, opens, offs;
static const char *said = "";

static void command(const char *c)
{
    const char *reply;
    enum ctl_action a = ctl_command(state, 1, c, &reply);
    if (reply) said = reply;
    if (a == ACT_STOP) { closes++; state = CTL_READY; said = "SAVED"; }
    if (a == ACT_START) { opens++; state = CTL_RECORDING; said = "REC"; }
    if (a == ACT_OFF) { closes += state == CTL_RECORDING; offs++; state = CTL_SAFE; said = "SAFE"; }
}

int main(void)
{
    /* repeated commands: answered again, carried out once */
    for (int i = 0; i < 4; i++) { said = ""; command("STOP"); assert(!strcmp(said, "SAVED")); }
    assert(closes == 1);
    for (int i = 0; i < 4; i++) { said = ""; command("START"); assert(!strcmp(said, "REC")); }
    assert(opens == 1);
    for (int i = 0; i < 4; i++) { said = ""; command("OFF"); assert(!strcmp(said, "SAFE")); }
    assert(closes == 2 && offs == 1);
    said = ""; command("START"); assert(!*said && opens == 1);

    /* STAT: every 5 s for a minute, with the writer stuck from 20 s to 24 s */
    int64_t last = 0, beat = 0, worst = 0;
    for (int64_t t = 0; t <= 60000000; t += 100000) {
        if (t < 20000000 || t >= 24000000) beat = t;
        if (ctl_stat_due(t, last, beat)) { if (t - last > worst) worst = t - last; last = t; }
    }
    assert(worst == STAT_US && last == 60000000);
    /* stuck for good: silence before the controller's 16 s are over */
    assert(!ctl_stat_due(100000000, 95000000, 100000000 - STALL_US));
    puts("controller timing tests passed");
    return 0;
}
