/* SPDX-License-Identifier: MIT */
#define BUILD_PEER
#include "peer.h"

static int anchor = 41;
static int *volatile link_address = &anchor;

int peer_pointer_ok(void)
{
    return link_address == &anchor && *link_address == 41;
}

/* Alternate integer and FP positions. The last two arguments use the stack. */
uint64_t mix(uint64_t a, double b, int c, float d, uint64_t e, double f)
{
    if (a != UINT64_C(0x100000005) || b != 2.5 || c != -17 ||
        d != 4.25f || e != UINT64_C(0x200000007) || f != -6.5)
        return 0;
    return (a << 1) + e;
}
