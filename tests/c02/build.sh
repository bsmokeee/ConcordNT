#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=0
src=$(cd "$(dirname "$0")" && pwd)
mkdir -- "${1:?new output directory}"
cd "$1"
cc=x86_64-w64-mingw32-gcc-posix
"$cc" --version
"$cc" -std=c17 -Wall -Wextra -Werror -O2 -municode -Wl,--no-insert-timestamp \
    "$src/sync.c" -o c02.exe
x86_64-w64-mingw32-objdump -p c02.exe > imports.txt
grep -i 'DLL Name:' imports.txt
for func in CreateEventW CreateSemaphoreW CreateMutexW WaitForSingleObject WaitForMultipleObjects QueryPerformanceCounter; do
    grep -w "$func" imports.txt
done
sha256sum c02.exe > build.sha256
cat build.sha256
