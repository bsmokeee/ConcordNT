/* SPDX-License-Identifier: MIT */
/* Static PE header inspection probe only; do not execute. No Win32 imports. */
.text
.globl fixture_entry
fixture_entry:
    xorl %eax, %eax
    ret
