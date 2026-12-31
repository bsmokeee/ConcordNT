// SPDX-License-Identifier: MIT
#include "corpus.h"
#include <pango/pangocairo.h>
#include <pango/pangofc-font.h>

static PangoFontDescription *description(const char *name)
{
    PangoFontDescription *d = pango_font_description_new();
    pango_font_description_set_family(d, name);
    pango_font_description_set_absolute_size(d, SIZE_PX * PANGO_SCALE);
    return d;
}

static int covers(PangoContext *context, const char *family, gunichar cp)
{
    PangoFontDescription *d = description(family);
    PangoFont *font = pango_context_load_font(context, d);
    if (!font) exit(2);
    int result = pango_font_has_char(font, cp);
    g_object_unref(font);
    pango_font_description_free(d);
    return result;
}

static void describe(PangoLayout *layout, const char *text)
{
    PangoLayoutIter *it = pango_layout_get_iter(layout);
    do {
        PangoLayoutRun *run = pango_layout_iter_get_run_readonly(it);
        if (!run) continue;
        PangoItem *entry = run->item;
        PangoGlyphString *shaped = run->glyphs;
        PangoRectangle logical;
        pango_layout_iter_get_run_extents(it, NULL, &logical);
        double x = LEFT + (double)logical.x / PANGO_SCALE;
        const char *base = text + entry->offset;
        FcPattern *pat = pango_fc_font_get_pattern(PANGO_FC_FONT(entry->analysis.font));
        FcChar8 *family, *path;
        int face;
        if (FcPatternGetString(pat, FC_FAMILY, 0, &family) != FcResultMatch ||
            FcPatternGetString(pat, FC_FILE, 0, &path) != FcResultMatch ||
            FcPatternGetInteger(pat, FC_INDEX, 0, &face) != FcResultMatch) exit(3);
        trace(g_utf8_pointer_to_offset(text, base), entry->num_chars, entry->analysis.level,
              (const char *)family, (const char *)path, face);
        for (int n = 0; n < shaped->num_glyphs; n++) {
            PangoGlyphInfo *item = &shaped->glyphs[n];
            double advance = (double)item->geometry.width / PANGO_SCALE;
            unsigned pos = g_utf8_pointer_to_offset(text, base + shaped->log_clusters[n]);
            glyph(pos, item->glyph, !item->glyph || !!(item->glyph & PANGO_GLYPH_UNKNOWN_FLAG),
                  x + advance / 2, advance);
            x += advance;
        }
    } while (pango_layout_iter_next_run(it));
    pango_layout_iter_free(it);
}

int main(void)
{
    printf("Pango %s Cairo %s %dpx 96dpi LTR\n", pango_version_string(),
           cairo_version_string(), SIZE_PX);
    cairo_surface_t *image = cairo_image_surface_create(CAIRO_FORMAT_RGB24, WIDTH, HEIGHT);
    cairo_t *cr = cairo_create(image);
    cairo_set_source_rgb(cr, 1, 1, 1);
    cairo_paint(cr);
    cairo_set_source_rgb(cr, 0, 0, 0);
    for (int i = 0; i < COUNT; ++i) {
        const struct line *row = &corpus[i];
        announce(row);
        PangoLayout *layout = pango_cairo_create_layout(cr);
        PangoContext *ctx = pango_layout_get_context(layout);
        pango_cairo_context_set_resolution(ctx, 96);
        pango_context_set_language(ctx, pango_language_from_string(row->locale));
        pango_context_set_base_dir(ctx, PANGO_DIRECTION_LTR);
        pango_layout_set_auto_dir(layout, FALSE);
        PangoFontDescription *d = description(row->family);
        pango_layout_set_font_description(layout, d);
        pango_font_description_free(d);
        pango_layout_set_text(layout, row->text, -1);
        if (row->alternate) {
            gunichar cp = g_utf8_get_char(row->text + 1);
            if (covers(ctx, row->family, cp) || !covers(ctx, row->alternate, cp)) return 4;
            PangoAttrList *attrs = pango_attr_list_new();
            PangoAttribute *pick = pango_attr_family_new(row->alternate);
            pick->start_index = 1;
            pick->end_index = g_utf8_next_char(row->text + 1) - row->text;
            pango_attr_list_insert(attrs, pick);
            pango_layout_set_attributes(layout, attrs);
            pango_attr_list_unref(attrs);
        }
        cairo_move_to(cr, LEFT, i * STEP + TOP);
        pango_cairo_show_layout(cr, layout);
        describe(layout, row->text);
        g_object_unref(layout);
    }
    cairo_surface_flush(image);
    if (cairo_status(cr) || cairo_surface_status(image)) return 5;
    unsigned char *data = cairo_image_surface_get_data(image);
    FILE *out = fopen("native.gray", "wb");
    if (!out) return 6;
    for (int y = 0; y < HEIGHT; ++y) {
        const unsigned char *p = data + y * cairo_image_surface_get_stride(image);
        for (int x = 0; x < WIDTH; ++x)
            if (fputc(p[4 * x + 1], out) == EOF) return 7;
    }
    cairo_destroy(cr);
    cairo_surface_destroy(image);
    return fclose(out) != 0;
}
