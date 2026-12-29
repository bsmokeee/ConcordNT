/* SPDX-License-Identifier: MIT */
/* Original portable A05 developer fixture; no NT runtime or privileged actions. */
#include <stdio.h>
#include <string.h>

static int file_roundtrip(void)
{
    const char name[] = "a05-fixture.bin";
    const unsigned char expected[] = {0x00, 0x01, 0x0a, 0x0d, 0x7f, 0x80, 0xff};
    unsigned char actual[sizeof expected];
    FILE *fp = fopen(name, "rb");
    if (fp != NULL) {
        fclose(fp);
        return 2; /* Refuse a pre-existing file. Run only in an empty test directory. */
    }
    fp = fopen(name, "wb");
    if (fp == NULL)
        return 3;
    size_t written = fwrite(expected, 1, sizeof expected, fp);
    int closed = fclose(fp);
    if (written != sizeof expected || closed != 0) {
        remove(name);
        return 4;
    }
    fp = fopen(name, "rb");
    if (fp == NULL) {
        remove(name);
        return 5;
    }
    size_t read_count = fread(actual, 1, sizeof actual, fp);
    int extra = fgetc(fp);
    int valid = read_count == sizeof actual && extra == EOF &&
                !ferror(fp) && memcmp(expected, actual, sizeof actual) == 0;
    closed = fclose(fp);
    int removed = remove(name);
    if (!valid || closed != 0 || removed != 0)
        return 6;
    return puts("file: round trip and cleanup OK") == EOF ? 7 : 0;
}

int main(int argc, char **argv)
{
    if (argc == 1)
        return puts("ConcordNT A05 console") == EOF ? 1 : 0;
    if (argc == 4 && strcmp(argv[1], "args") == 0)
        return printf("arg1=[%s]\narg2=[%s]\n", argv[2], argv[3]) < 0 ? 1 : 0;
    if (argc == 2 && strcmp(argv[1], "stdin") == 0) {
        char line[64];
        if (fgets(line, sizeof line, stdin) == NULL ||
            fgetc(stdin) != EOF || ferror(stdin))
            return 2;
        return printf("stdin: %s", line) < 0 ? 1 : 0;
    }
    if (argc == 2 && strcmp(argv[1], "file") == 0)
        return file_roundtrip();
    if (argc == 2 && strcmp(argv[1], "error") == 0) {
        fputs("fixture: intentional failure\n", stderr);
        return 37;
    }
    fputs("fixture: unsupported arguments\n", stderr);
    return 64;
}
