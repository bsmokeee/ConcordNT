// SPDX-License-Identifier: MIT
// Relay Steps 1.0, an original offline console game for E04.
#include <stdio.h>

int main(void)
{
    int x = 0, y = 0, lights = 0;
    puts("Relay Steps 1.0 | 4x3 | N E S W | 6 turns");
    puts("Light (1,0) and (2,2), then finish at (3,1). North adds 1 to y.");
    for (int turn = 0; turn < 6; ++turn) {
        printf("turn %d at %d,%d lights %d\n", turn + 1, x, y, lights);
        fflush(stdout);
        int key;
        do {
            key = getchar();
        } while (key == '\n' || key == '\r' || key == ' ');
        switch (key) {
        case 'N': ++y; break;
        case 'E': ++x; break;
        case 'S': --y; break;
        case 'W': --x; break;
        default: puts("INVALID"); return 3;
        }
        if (x < 0 || x > 3 || y < 0 || y > 2) {
            puts("OUTSIDE");
            return 2;
        }
        if (x == 1 && y == 0) lights |= 1;
        if (x == 2 && y == 2) lights |= 2;
        if (x == 3 && y == 1 && lights == 3) {
            puts("WIN");
            return 0;
        }
    }
    puts("TIMEOUT");
    return 1;
}
