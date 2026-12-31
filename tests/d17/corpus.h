// SPDX-License-Identifier: MIT
// All test strings are in the BMP. A character index therefore equals a
// UTF-16 code-unit index. The Pango fixture converts from UTF-8 byte offsets.
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { WIDTH = 360, STEP = 72, SIZE_PX = 38, LEFT = 12, TOP = 3 };
#define PRIMARY "DejaVu Sans"
#define SC "Noto Sans CJK SC"
#define JP "Noto Sans CJK JP"

struct line {
    const char *name, *locale, *text, *family, *alternate;
};

static const struct line corpus[] = {
    {"sq", "sq-AL", "Ç ç Ë ë", PRIMARY, NULL},
    {"sq-marks", "sq-AL", "C\u0327 c\u0327 E\u0308 e\u0308", PRIMARY, NULL},
    {"de", "de-DE", "Ä ö ß", PRIMARY, NULL},
    {"de-marks", "de-DE", "A\u0308 o\u0308 ß", PRIMARY, NULL},
    {"ru", "ru-RU", "Привет", PRIMARY, NULL},
    {"isolated", "ar-EG", "ب", PRIMARY, NULL},
    {"mixed", "ar-EG", "A بب 12 B", PRIMARY, NULL},
    {"zh", "zh-CN", "简体中文", SC, NULL},
    {"ja", "ja-JP", "日本語かな", JP, NULL},
    {"zh-auto", "zh-CN", "A中B", PRIMARY, NULL},
    {"ja-auto", "ja-JP", "A中B", PRIMARY, NULL},
    {"zh-pick", "zh-CN", "A中B", PRIMARY, SC},
    {"ja-pick", "ja-JP", "A中B", PRIMARY, JP},
    {"missing", "vai-LR", "A\uA500B", PRIMARY, NULL},
};

enum { COUNT = sizeof corpus / sizeof *corpus, HEIGHT = COUNT * STEP };

static void announce(const struct line *row)
{
    printf("CASE\t%s\t%s\t%s\t%s\t%s\n", row->name, row->locale, row->text,
           row->family, row->alternate ? row->alternate : "-");
}

static void trace(unsigned start, unsigned count, unsigned level,
                  const char *family, const char *file, unsigned index)
{
    printf("RUN\t%u\t%u\t%u\t%s\t%s\t%u\n", start, count, level, family, file, index);
}

static void glyph(unsigned cluster, unsigned id, int missing, double x, double advance)
{
    printf("GLYPH\t%u\t%u\t%d\t%.3f\t%.3f\n", cluster, id, missing, x, advance);
}
