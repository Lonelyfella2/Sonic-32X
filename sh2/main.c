/*
 * SH-2 side of the Purish Engine 32X port.
 *
 * Master + slave: draw the Green Hill background into the 32X framebuffer
 * (master lines 0-111, slave 112-223), each section with its own scroll
 * position, behind the Mega Drive planes and sprites.
 * Slave: also plays the engine's DAC samples (drums, "SEGA") on the 32X PWM,
 * fed by DMA from two buffers it mixes in the DMA-complete interrupt.
 *
 * COMM registers (word offsets from 0x20004020, written by the 68000):
 *   0 upper clouds X    2 middle clouds X    4 lower clouds X
 *   6 mountains X       8 hills X           10 camera X (bottom of the water)
 *  12 low byte: background Y (0-32, as Deform_GHZ computes it)
 *     high byte: brightness 0-32 (black to normal), 33-64 (towards white),
 *                0xFF = background layer off
 *  14 PWM sample state (see 32X/MarsPCM.asm):
 *     bits 15-12 play counter (changes on every "play")
 *     bits 11-8  volume attenuation 0-15
 *     bits  7-6  pan: bit 7 left, bit 6 right
 *     bit   5    paused
 *     bits  4-0  sample number (ID - $80), 0 = stopped
 */
#include <stdint.h>
#include "bg_info.h"
#include "lz_info.h"
#include "mz_info.h"

#define SCREEN_LINES    224
#define SCREEN_LONGS    (320 / 4)
#define SPLIT_LINE      112     /* master draws lines 0-111, slave 112-223 */
#define READY_MAGIC     0x52454459u

/* The background in SDRAM: Green Hill's (and the title's) as linked, or
   Labyrinth Zone's, copied over it from ROM by load_bg(). */
extern uint16_t bg_pal[256];
extern uint8_t bg_segs[];
extern uint16_t bg_map[];

#define BG_GHZ          0
#define BG_LZ           1
#define BG_MZ           2
#define BG_GEN          3       /* banded: Spring Yard, Scrap Brain, Star Light, Final Zone */
#define ROM(off)        ((const uint8_t *)(0x02000000 + (off)))
#define CACHE_PURGE() do { *(volatile uint8_t *)0xFFFFFE92 = 0x10; *(volatile uint8_t *)0xFFFFFE92 = 0x11; } while (0)

#if LZ_SEGS_BYTES > BG_SEGS_BYTES || LZ_MAP_BYTES > BG_MAP_BYTES
#error "Labyrinth Zone background must fit in the space of the Green Hill one"
#endif
/* Marble Zone's data goes in bg_segs and runs on into bg_map (bgdata.s puts
   them one after the other) */
#if MZ_DATA_BYTES > BG_SEGS_BYTES + BG_MAP_BYTES
#error "Marble Zone background must fit in the space of the Green Hill one"
#endif
/* The banded backgrounds (mars_bg_gen.py) are checked against
   BG_SEGS_BYTES + BG_MAP_BYTES when they are made (build.lua) */

#define REG16(a)        (*(volatile uint16_t *)(a))
#define COMM(n)         REG16(0x20004020 + (n))
#define DISPMODE        REG16(0x20004100)
#define FBCTL           REG16(0x2000410A)
#define CRAM            ((volatile uint16_t *)0x20004200)
#define FRAMEBUF        ((volatile uint16_t *)0x24000000)

#define FBCTL_VBLK      0x8000
#define FBCTL_FS        0x0001
#define DISP_BLANK      0
#define DISP_PACKED     1       /* 256-colour packed pixels, PRI=0 */

typedef struct {
    int16_t c1, c2, c3, mtn, hills, cam, bgy;
    int16_t mode;               /* BG_GHZ or BG_LZ */
    int16_t loads;              /* changes whenever load_bg() replaced the data */
} params_t;
#define N_PARAMS 9

typedef struct {
    uint32_t ready;
    uint32_t go;
    uint32_t done;
    int16_t p[N_PARAMS + 1];    /* params, then the back buffer's number */
} shared_t;

static shared_t shared_mem __attribute__((aligned(16)));
/* Both SH-2s cache SDRAM separately; share this through the cache-through mirror. */
#define SHARED ((volatile shared_t *)((uint32_t)&shared_mem | 0x20000000))

static inline uint32_t fetch(const uint8_t *segs, const uint16_t *map, int q)
{
    return *(const uint32_t *)(segs + map[q >> 1] + ((q & 1) << 2));
}

#define DRAW_SHIFTED(SH)                                                \
    do {                                                                \
        uint32_t a = fetch(segs, map, q), b;                                  \
        for (j = 0; j < SCREEN_LONGS; j++) {                            \
            if (++q == longs) q = 0;                            \
            b = fetch(segs, map, q);                                          \
            dst[j] = (a << (SH)) | (b >> (32 - (SH)));                  \
            a = b;                                                      \
        }                                                               \
    } while (0)

/* Copy 320 pixels of image row r, starting at image column x, to a screen line. */
static void draw_row(volatile uint32_t *dst, int r, int x, int width, const uint8_t *segs)
{
    const uint16_t *map = bg_map + r * (width >> 3);
    const int longs = width >> 2;
    int q = x >> 2, j;

    switch (x & 3) {
    case 0:
        for (j = 0; j < SCREEN_LONGS; j++) {
            dst[j] = fetch(segs, map, q);
            if (++q == longs) q = 0;
        }
        break;
    case 1: DRAW_SHIFTED(8); break;
    case 2: DRAW_SHIFTED(16); break;
    default: DRAW_SHIFTED(24); break;
    }
}

static int wrap_x(int x, int width)
{
    x %= width;
    return x < 0 ? x + width : x;
}

/* What each framebuffer line holds now: image row << 16 | column, per
   buffer. A line is only redrawn when that changes, so sections that
   aren't scrolling cost nothing. Read and written through the cache-through
   mirror because the master and slave both use it. */
uint32_t row_key_mem[2][SCREEN_LINES] __attribute__((aligned(16)));   /* the 3D special stage borrows it too (ss.c) */
#define ROW_KEY ((volatile uint32_t (*)[SCREEN_LINES])((uint32_t)row_key_mem | 0x20000000))
#define KEY_NONE 0xFFFFFFFFu

__attribute__((optimize("Os"))) static void forget_rows(void)
{
    int b, i;
    for (b = 0; b < 2; b++)
        for (i = 0; i < SCREEN_LINES; i++) ROW_KEY[b][i] = KEY_NONE;
}

/* Labyrinth Zone: c1 = camera X, c2 = water line on screen, bgy = vertical
   position 0-32. Seven slices from art/lz_bg_parallax_ref.png, the outer
   rocks fastest and the waterfall cave slowest. Lines below the water line
   use the underwater copy of the strips (colours 128 and up). */
static void render_lz(const params_t *p, int y0, int y1, int buf)
{
    int voff = p->bgy * (LZ_HEIGHT - SCREEN_LINES) / 32;
    int32_t cam = (uint16_t)p->c1;
    int xs[4], s;

    if (voff < 0) voff = 0;
    if (voff > LZ_HEIGHT - SCREEN_LINES) voff = LZ_HEIGHT - SCREEN_LINES;
    xs[0] = wrap_x(cam >> 1, LZ_WIDTH);           /* outer rocks: 1/2 */
    xs[1] = wrap_x((cam * 3) >> 3, LZ_WIDTH);     /* small rocks: 3/8 */
    xs[2] = wrap_x((cam * 5) >> 4, LZ_WIDTH);     /* thin ledges: 5/16 */
    xs[3] = wrap_x(cam >> 2, LZ_WIDTH);           /* waterfall cave: 1/4 */

    for (s = y0; s < y1; s++) {
        int r = s + voff, x, wet = s >= p->c2;
        if (r < LZ_ROW_S1 || r >= LZ_ROW_S6)        x = xs[0];
        else if (r < LZ_ROW_S2 || r >= LZ_ROW_S5)   x = xs[1];
        else if (r < LZ_ROW_S3 || r >= LZ_ROW_S4)   x = xs[2];
        else                                        x = xs[3];
        {
            uint32_t key = ((uint32_t)r << 16) | (uint32_t)x | (wet << 15);
            if (ROW_KEY[buf][s] == key) continue;   /* already there */
            ROW_KEY[buf][s] = key;
        }
        draw_row((volatile uint32_t *)(FRAMEBUF + 0x100 + s * 160), r, x, LZ_WIDTH,
                 wet ? bg_segs + LZ_SEGS_WATER : bg_segs);
    }
}

/* Put screen line s together from 8x8 tiles: map is the picture's block
   row (16x16 blocks of four tile numbers), rr the picture row, x the first
   column, w the picture's width. Tile numbers with bit 15 set are Marble
   Zone torch tiles (frame * 10 + k). */
static void tile_line(int s, const uint16_t *map, const uint16_t *blocks, int rr, int x, int w, int frame, uint32_t or_mask)
{
    const uint8_t *tiles = bg_segs;
    uint32_t line[41 * 2 + 2];
    int c = x >> 3, sub = ((rr >> 3) & 1) * 2, ln = (rr & 7) * 8, i, j, sh;
    for (i = 0; i < 41; i++) {
        unsigned e = blocks[map[c >> 1] * 4 + sub + (c & 1)];
        const uint32_t *t;
        if (e & 0x8000) e = frame * 10 + (e & 0x7FFF);
        t = (const uint32_t *)(tiles + e * 64 + ln);
        line[i * 2] = t[0] | or_mask;
        line[i * 2 + 1] = t[1] | or_mask;
        if (++c == w >> 3) c = 0;
    }
    {
        volatile uint32_t *dst = (volatile uint32_t *)(FRAMEBUF + 0x100 + s * 160);
        const uint32_t *src = line + ((x & 7) >> 2);
        sh = (x & 3) * 8;
        if (!sh)
            for (j = 0; j < SCREEN_LONGS; j++) dst[j] = src[j];
        else
            for (j = 0; j < SCREEN_LONGS; j++) dst[j] = (src[j] << sh) | (src[j + 1] >> (32 - sh));
    }
}

/* Marble Zone (mz_bg.bin, see mars_bg_mz.py): c1 = camera X, c2 = picture
   row at the top of the screen, bgy = torch frame (0-3). Rows 0 to
   MZ_OUT_H-1 are outdoors, scrolling like the original's (REV01
   Deform_MZ): clouds from 1/2 the camera's speed at the top to 1/5 at the
   horizon, mountains 1/4, grass and ruins 1/2. Below them the indoor wall
   (repeating downwards) at 3/4. Each line is put together from 8x8 tiles
   in a line buffer, then copied to the framebuffer at the right offset. */
static void render_mz(const params_t *p, int y0, int y1, int buf)
{
    const uint16_t *blocks = (const uint16_t *)(bg_segs + MZ_BLOCKS_OFF);
    int32_t cam = (uint16_t)p->c1;
    int frame = p->bgy & 3, s;

    for (s = y0; s < y1; s++) {
        int r = p->c2 + s, x, w, rr;
        const uint16_t *map;
        uint32_t key;
        if (r < MZ_OUT_H) {
            if (r < MZ_ROW_MOUNTAINS) {
                int k = r < MZ_ROW_SKY ? r : MZ_ROW_SKY - 1;
                x = cam * (5 * (MZ_ROW_SKY - 1) - 3 * k) / (10 * (MZ_ROW_SKY - 1));
            } else if (r < MZ_ROW_GRASS) x = cam >> 2;
            else x = cam >> 1;
            w = MZ_OUT_W; rr = r;
            map = (const uint16_t *)(bg_segs + MZ_OUT_MAP_OFF) + (r >> 4) * (MZ_OUT_W / 16);
            key = (uint32_t)r << 16;
        } else {
            rr = (r - MZ_OUT_H) % MZ_IN_H;
            x = (cam * 3) >> 2;
            w = MZ_IN_W;
            map = (const uint16_t *)(bg_segs + MZ_IN_MAP_OFF) + (rr >> 4) * (MZ_IN_W / 16);
            key = ((uint32_t)(MZ_OUT_H + rr) << 16) | ((uint32_t)frame << 30);
        }
        x = wrap_x(x, w);
        key |= (uint32_t)x;
        if (ROW_KEY[buf][s] == key) continue;   /* already there */
        ROW_KEY[buf][s] = key;
        tile_line(s, map, blocks, rr, x, w, frame, 0);
    }
}

/* Banded backgrounds (<zone>_bg.bin, see mars_bg_gen.py): c1 = camera X,
   c2 = the original's background Y, cam = first line under water (224 =
   none). The data starts with a header: the band table (last row + 1 and
   speed of each band), the vertical map, and one or two pictures stacked
   top to bottom. The background Y is mapped section by section onto the
   picture's rows, or wraps (flag 1). Under the water line (flag 2) the
   tiles are drawn with colours 128 and up, a blue-green copy. Lines are
   built from 8x8 tiles as in render_mz. */
typedef struct { uint16_t n_bands, n_vmap, flags, n_pics; struct { uint16_t w, h; uint32_t map; } pic[2]; uint32_t blocks; uint16_t n_cyc, n_anim; } gen_hdr_t;
typedef struct { uint16_t end, pad; uint32_t speed; } gen_band_t;

static void render_gen(const params_t *p, int y0, int y1, int buf)
{
    const gen_hdr_t *h = (const gen_hdr_t *)bg_segs;
    const gen_band_t *bands = (const gen_band_t *)(bg_segs + 32);
    const int16_t *vm = (const int16_t *)(bands + h->n_bands);
    const uint16_t *blocks = (const uint16_t *)(bg_segs + h->blocks);
    int32_t cam = (uint16_t)p->c1;
    int total = h->pic[0].h + (h->n_pics > 1 ? h->pic[1].h : 0);
    int bgy = p->c2, top, band = 0, s, i, water = (h->flags & 2) ? p->cam : SCREEN_LINES;

    if (h->flags & 1) {
        top = bgy % total;
        if (top < 0) top += total;
    } else {
        for (i = 1; i < h->n_vmap - 1 && bgy >= vm[i * 2]; i++) ;
        top = vm[i * 2 - 1] + (bgy - vm[i * 2 - 2]) * (vm[i * 2 + 1] - vm[i * 2 - 1]) / (vm[i * 2] - vm[i * 2 - 2]);
        if (top > total - SCREEN_LINES) top = total - SCREEN_LINES;
        if (top < 0) top = 0;
    }
    for (s = y0; s < y1; s++) {
        int r = top + s, x, w, rr, k;
        const uint16_t *map;
        uint32_t key, wet = s >= water;
        if (r >= total) r -= total;     /* wrapping */
        if (r < (int)bands[band].end) band = 0;
        while (band < h->n_bands - 1 && r >= bands[band].end) band++;
        x = (cam * bands[band].speed) >> 16;
        k = (h->n_pics > 1 && r >= h->pic[0].h);
        rr = k ? r - h->pic[0].h : r;
        w = h->pic[k].w;
        map = (const uint16_t *)(bg_segs + h->pic[k].map) + (rr >> 4) * (w >> 4);
        x = wrap_x(x, w);
        key = ((uint32_t)r << 16) | (uint32_t)x | (wet << 31);
        if (ROW_KEY[buf][s] == key) continue;   /* already there */
        ROW_KEY[buf][s] = key;
        tile_line(s, map, blocks, rr, x, w, 0, wet ? 0x80808080u : 0);
    }
}

static void render(const params_t *p, int y0, int y1, int buf)
{
    int voff = p->bgy * (BG_HEIGHT - SCREEN_LINES) / 32;
    int32_t step, wx;
    int s;

    if (p->mode == BG_LZ) {
        render_lz(p, y0, y1, buf);
        return;
    }
    if (p->mode == BG_MZ) {
        render_mz(p, y0, y1, buf);
        return;
    }
    if (p->mode == BG_GEN) {
        render_gen(p, y0, y1, buf);
        return;
    }
    if (voff < 0) voff = 0;
    if (voff > BG_HEIGHT - SCREEN_LINES) voff = BG_HEIGHT - SCREEN_LINES;

    /* Water: each line scrolls a little faster than the one above it, from
       the hills' speed at the shoreline to the camera's speed at the bottom,
       as in Deform_GHZ. 16.16 fixed point. */
    step = ((int32_t)(p->cam - p->hills) << 16) / (BG_HEIGHT - BG_ROW_WATER);

    for (s = y0; s < y1; s++) {
        int r = s + voff, x;
        if (r < BG_ROW_CLOUD2)          x = p->c1;
        else if (r < BG_ROW_CLOUD3)     x = p->c2;
        else if (r < BG_ROW_MOUNTAINS)  x = p->c3;
        else if (r < BG_ROW_HILLS)      x = p->mtn;
        else if (r < BG_ROW_WATER)      x = p->hills;
        else {
            wx = ((int32_t)p->hills << 16) + step * (r - BG_ROW_WATER);
            x = wx >> 16;
        }
        x = wrap_x(x, BG_WIDTH);
        {
            uint32_t key = ((uint32_t)r << 16) | (uint32_t)x;
            if (ROW_KEY[buf][s] == key) continue;   /* already there */
            ROW_KEY[buf][s] = key;
        }
        draw_row((volatile uint32_t *)(FRAMEBUF + 0x100 + s * 160), r, x, BG_WIDTH, bg_segs);
    }
}

/* Spin without touching the bus. Polling 32X registers flat out is slow in
   accurate emulators (Ares leaves its SH-2 recompiler on every COMM or
   FBCTL read), so every wait below pauses between reads. */
static inline void pause(int n)
{
    while (n-- > 0) __asm volatile("nop");
}

static void wait_vblank_start(void)
{
    while (FBCTL & FBCTL_VBLK) pause(64);
    while (!(FBCTL & FBCTL_VBLK)) pause(64);
}

static int shown_fb;

static void flip(void)
{
    shown_fb ^= 1;
    FBCTL = shown_fb;
    while ((FBCTL & FBCTL_FS) != shown_fb) pause(64);   /* swaps at the next vblank */
}

void ss_flip(void) { flip(); }
void ss_wait_vblank(void) { wait_vblank_start(); }
extern void ss_run(int stage);
extern void ss_slave_poll(void);

/* The waterfalls in ghz_bg.png use these four colours, darkest first. They
   rotate one step every time Sonic 1's PalCycle_GHZ does (the 68000 sends
   the step in COMM12 bits 6-7), so the waterfalls shimmer as in the
   original. */
static const uint8_t waterfall[4] = {64, 65, 66, 67};   /* see 32X/tools/ghz_bg_waterfalls.py */

__attribute__((optimize("Os"))) static void load_palette(int bri, int step, int mode)
{
    int i;
    for (i = 0; i < 256; i++) {
        uint16_t c = bg_pal[i];
        int k;
        for (k = 0; k < 4 && mode == BG_GHZ; k++)
            if (i == waterfall[k]) c = bg_pal[waterfall[(k - step) & 3]];
        int r = c & 31, g = (c >> 5) & 31, b = (c >> 10) & 31;
        if (bri <= 32) {
            r = (r * bri) >> 5; g = (g * bri) >> 5; b = (b * bri) >> 5;
        } else {
            int w = bri - 32;
            r += ((31 - r) * w) >> 5; g += ((31 - g) * w) >> 5; b += ((31 - b) * w) >> 5;
        }
        CRAM[i] = (b << 10) | (g << 5) | r;
    }
}

__attribute__((optimize("Os"))) static void copy32(void *dst, const uint8_t *src, uint32_t n)
{
    uint32_t i;
    for (i = 0; i < n; i += 4)
        *(uint32_t *)((uint8_t *)dst + i) = *(const uint32_t *)(src + i);
}

/* Palette cycles and tile animations of a banded background (after the
   band table and vertical map in its header, see mars_bg_gen.py), worked
   out from the 68000's frame count t. Returns 1 if colours changed (the
   palette needs loading again), 2 if tiles changed (rows need redrawing). */
static uint8_t gen_cur[16] __attribute__((aligned(4)));
static int gen_animate(unsigned t)
{
    const gen_hdr_t *h = (const gen_hdr_t *)bg_segs;
    const uint8_t *e = bg_segs + 32 + h->n_bands * 8 + h->n_vmap * 4;
    int i, k = 0, r = 0, wet = (h->flags & 2) ? 2 : 1;
    for (i = 0; i < h->n_cyc && k < 16; i++, k++) {
        int n = e[1], st = (t / e[3] + e[2]) % n;
        const uint16_t *c = (const uint16_t *)(e + 4);
        if (gen_cur[k] != st) {
            gen_cur[k] = st;
            bg_pal[e[0]] = c[st];
            if (wet == 2) bg_pal[e[0] | 0x80] = c[n + st];
            r |= 1;
        }
        e += 4 + n * 2 * wet;
    }
    for (i = 0; i < h->n_anim && k < 16; i++, k++) {
        const uint16_t *a = (const uint16_t *)e;
        const uint8_t *sq = e + 12;
        int pos = t % a[5], j = 0;
        while (pos >= sq[j * 2 + 1]) pos -= sq[j * 2 + 1], j++;
        if (gen_cur[k] != sq[j * 2]) {
            gen_cur[k] = sq[j * 2];
            copy32(bg_segs + a[0] * 64, bg_segs + *(const uint32_t *)(e + 4) + sq[j * 2] * a[1] * 64, a[1] * 64);
            r |= 2;
        }
        e += 12 + ((a[4] * 2 + 3) & ~3);
    }
    return r;
}

/* Put a zone's background in SDRAM. Green Hill's comes back from the SH-2
   program's own image in ROM; Labyrinth Zone's is lz_bg.bin (palette,
   strips, map) at lz_off. The slave purges its cache when it sees the new
   load count. */
__attribute__((optimize("Os"))) static void load_bg(int mode, uint32_t prog_off, uint32_t lz_off)
{
    if (mode == BG_LZ) {
        const uint8_t *src = ROM(lz_off);
        copy32(bg_pal, src, 512);
        copy32(bg_segs, src + 512, LZ_SEGS_BYTES);
        copy32(bg_map, src + 512 + LZ_SEGS_BYTES, LZ_MAP_BYTES);
    } else if (mode == BG_MZ) {
        const uint8_t *src = ROM(lz_off);
        copy32(bg_pal, src, 512);
        copy32(bg_segs, src + 512, MZ_DATA_BYTES);
    } else if (mode == BG_GEN) {      /* size not known here: copy the most there is room for */
        const uint8_t *src = ROM(lz_off);
        volatile uint32_t *gc = (volatile uint32_t *)gen_cur;     /* (volatile: not a memset call) */
        copy32(bg_pal, src, 512);
        copy32(bg_segs, src + 512, BG_SEGS_BYTES + BG_MAP_BYTES);
        gc[0] = gc[1] = gc[2] = gc[3] = 0xFFFFFFFFu;     /* nothing applied yet */
    } else {
#define PROG(sym) ROM(prog_off + ((uint32_t)(sym) - 0x06000000))
        copy32(bg_pal, PROG(bg_pal), 512);
        copy32(bg_segs, PROG(bg_segs), BG_SEGS_BYTES);
        copy32(bg_map, PROG(bg_map), BG_MAP_BYTES);
#undef PROG
    }
}

__attribute__((optimize("Os"))) static void init_framebuffers(void)
{
    int k, i;
    for (k = 0; k < 2; k++) {
        volatile uint16_t *fb = FRAMEBUF;
        for (i = 0; i < 256; i++)
            fb[i] = 0x100 + (i < SCREEN_LINES ? i : 0) * 160;
        for (i = 0x100; i < 0x100 + SCREEN_LINES * 160; i++)
            fb[i] = 0;
        flip();
    }
}

/* Layer off (level select, special stage results, other zones): besides
   DISP_BLANK, empty both framebuffers and make colour 0 see-through, so the
   Mega Drive picture shows even on an emulator that keeps showing the 32X
   framebuffer while blanked. The next "on" redraws everything and reloads
   the palette. */
__attribute__((optimize("Os"))) static void blank_layer(void)
{
    wait_vblank_start();
    DISPMODE = DISP_BLANK;
    init_framebuffers();
    CRAM[0] = 0x8000;
    forget_rows();
}

__attribute__((optimize("Os"))) void master_main(void)
{
    uint16_t ctl;
    params_t p, last = {0};
    int on = 0, have_last = 0, cur_bri = -1, blanked = 0;
    int loaded = BG_GHZ;        /* what's in SDRAM now (-1: needs reloading) */
    int16_t loads = 0;
    uint32_t prog_off = 0;      /* where the SH-2 program is in ROM */
    uint32_t loaded_off = 0;    /* ROM offset of the zone data in SDRAM now */

    DISPMODE = DISP_BLANK;
    shown_fb = FBCTL & FBCTL_FS;
    init_framebuffers();
    forget_rows();

    /* Don't rely on the boot ROM's copy for the background data at the end
       of the program image (some emulators copy less of it): reload Green
       Hill's from ROM. The 32X header at $3D4 says where the image is. */
    prog_off = *(const uint32_t *)ROM(0x3D4);
    load_bg(BG_GHZ, prog_off, 0);
    CRAM[0] = 0x8000;
    blanked = 1;

    SHARED->go = 0;
    SHARED->done = 0;
    SHARED->ready = READY_MAGIC;

    for (;;) {
        int bri, i, same, step;

        do {                    /* read a consistent set of values */
            ctl = COMM(12);
            p.c1 = COMM(0); p.c2 = COMM(2); p.c3 = COMM(4);
            p.mtn = COMM(6); p.hills = COMM(8); p.cam = COMM(10);
        } while (COMM(12) != ctl || COMM(0) != (uint16_t)p.c1 || COMM(10) != (uint16_t)p.cam);
        if ((ctl >> 8) == 0xFE) {      /* 3D special stage (ss.c) */
            if (on) { wait_vblank_start(); DISPMODE = DISP_BLANK; on = 0; }
            ss_run(ctl & 0xFF);
            if (loaded != BG_GHZ) loaded = -1;  /* map is Green Hill's again */
            blank_layer();          /* the stage drew over both buffers */
            on = 0; have_last = 0; cur_bri = -1; blanked = 1;
            continue;
        }
        p.bgy = ctl & 0x3F;
        step = (ctl >> 6) & 3;      /* waterfall colour cycle */
        bri = ctl >> 8;
        p.mode = BG_GHZ;
        if (bri != 0xFF && (bri & 0x80))    /* low byte bit 7: Marble Zone, */
            p.mode = (ctl & 0x80) ? ((ctl & 0x40) ? BG_GEN : BG_MZ) : BG_LZ;  /* bits 7+6: banded (mars_bg_gen.py) */
        if (p.mode != BG_GHZ) {
            /* Labyrinth/Marble/Spring Yard Zone: COMM4/6 = lz_bg.bin, mz_bg.bin or syz_bg.bin,
               COMM8/10 = SH-2 program */
            uint32_t lz_off = ((uint32_t)(uint16_t)p.c3 << 16) | (uint16_t)p.mtn;
            /* prog_off stays the header's value: COMM8/10 can still hold
               another mode's numbers when COMM12 is read just before the
               68000 posts a new frame, and a wrong prog_off here broke
               Green Hill's background the next time it was reloaded
               (title screen or GHZ after Marble/Labyrinth Zone). */
            bri &= 0x7F;
            step = 0;
            if ((loaded != p.mode || loaded_off != lz_off) && lz_off >= 0x400 && lz_off < 0x400000) {
                if (on) { wait_vblank_start(); DISPMODE = DISP_BLANK; on = 0; }
                load_bg(p.mode, prog_off, lz_off);
                loaded = p.mode; loaded_off = lz_off; loads++;
                forget_rows(); have_last = 0; cur_bri = -1;
            }
            if (loaded != p.mode || loaded_off != lz_off) { pause(1000); continue; }    /* offset not posted yet */
        } else if (bri != 0xFF && loaded != BG_GHZ) {
            if (on) { wait_vblank_start(); DISPMODE = DISP_BLANK; on = 0; }
            load_bg(BG_GHZ, prog_off, 0);
            loaded = BG_GHZ; loads++;
            forget_rows(); have_last = 0; cur_bri = -1;
        }
        if (p.mode == BG_GEN && bri != 0xFF) {     /* COMM8 (p.hills): the 68000's frame count */
            int ch = gen_animate((uint16_t)p.hills);
            if (ch & 2) { forget_rows(); loads++; }
            if (ch & 1) cur_bri = -1;
        }
        p.loads = loads;
        if (bri == 0xFF) {
            if (on || !blanked) {
                blank_layer();
                on = 0; cur_bri = -1; blanked = 1;
            }
            have_last = 0;
            pause(2000);            /* layer off: check back now and then */
            continue;
        }
        if (bri > 64) bri = 64;

        same = have_last && p.c1 == last.c1 && p.c2 == last.c2 && p.c3 == last.c3
            && p.mtn == last.mtn && p.hills == last.hills && p.cam == last.cam
            && p.bgy == last.bgy && p.mode == last.mode && p.loads == last.loads;
        if (!same) {
            volatile shared_t *sh = SHARED;
            const int16_t *pp = &p.c1;
            for (i = 0; i < N_PARAMS; i++) sh->p[i] = pp[i];
            sh->p[N_PARAMS] = shown_fb ^ 1;     /* drawing into the hidden one */
            sh->go = sh->go + 1;
            render(&p, 0, SPLIT_LINE, shown_fb ^ 1);
            while (sh->done != sh->go) pause(16);
            flip();
            last = p;
            have_last = 1;
        } else if ((bri | step << 8) != cur_bri || !on) {
            wait_vblank_start();
        } else {
            pause(1000);            /* idle: poll gently */
            continue;
        }
        if ((bri | step << 8) != cur_bri) {     /* brightness or waterfall step */
            load_palette(bri, step, p.mode);
            cur_bri = bri | step << 8;
        }
        if (!on) {
            DISPMODE = DISP_PACKED;
            on = 1; blanked = 0;
        }
    }
}

/* ---------------------------------------------------------------------------
 * PWM sample playback (slave SH-2)
 * ------------------------------------------------------------------------- */
typedef struct {
    uint32_t offset, length, step, sfx;
} pcm_sample_t;
#include "pcm_table.h"

extern const int8_t pcm_data[];

#define PWM_CTRL        REG16(0x20004030)
#define PWM_CYCLE       REG16(0x20004032)
#define PWM_MONO        REG16(0x20004038)
#define PWM_LR_ADDR     0x20004034          /* a long written here sets L and R */

#define DMA_SAR1        (*(volatile uint32_t *)0xFFFFFF90)
#define DMA_DAR1        (*(volatile uint32_t *)0xFFFFFF94)
#define DMA_TCR1        (*(volatile uint32_t *)0xFFFFFF98)
#define DMA_CHCR1       (*(volatile uint32_t *)0xFFFFFF9C)
#define DMA_VCR1        (*(volatile uint32_t *)0xFFFFFFA8)
#define DMA_DRCR1       (*(volatile uint8_t  *)0xFFFFFE72)
#define DMA_DMAOR       (*(volatile uint32_t *)0xFFFFFFB0)
#define INT_IPRA        (*(volatile uint16_t *)0xFFFFFEE2)

#define PWM_BUF_SAMPLES 256                 /* ~11.6 ms per buffer at 22050 Hz */
#define PWM_GAIN_SHIFT  10                  /* sample * vol_table * 4 >> 10: about Mega PCM's level */

static uint32_t pwm_buf[2][PWM_BUF_SAMPLES] __attribute__((aligned(16)));
static int pwm_bufidx;
static int pwm_center;

static struct {
    const int8_t *data;
    uint32_t pos, end, step;    /* 16.16 */
    int active, sfx;
} voice;
static uint16_t pcm_state;
static int pcm_gain_l, pcm_gain_r, pcm_paused;

/* Mega PCM volume steps (0 = loudest, 15 = quietest), about 1 dB each. */
static const uint8_t vol_table[16] = {
    255, 228, 203, 181, 161, 144, 128, 114, 102, 91, 81, 72, 64, 57, 51, 45
};

static void pcm_read_state(void)
{
    uint16_t st = COMM(14);
    int idx, g;

    if (st == pcm_state)
        return;
    idx = st & 31;
    if (idx == 0) {
        voice.active = 0;
    } else if ((st ^ pcm_state) & 0xF000) {             /* new "play" */
        if (idx <= PCM_COUNT && pcm_table[idx - 1].length
            && !(voice.active && voice.sfx && !pcm_table[idx - 1].sfx)) {
            const pcm_sample_t *s = &pcm_table[idx - 1];
            voice.data = pcm_data + s->offset;
            voice.pos = 0;
            voice.end = s->length << 16;
            voice.step = s->step;
            voice.sfx = s->sfx;
            voice.active = 1;
        }
    }
    pcm_paused = (st >> 5) & 1;
    g = vol_table[(st >> 8) & 15] * 4;
    pcm_gain_l = (st & 0x80) ? g : 0;
    pcm_gain_r = (st & 0x40) ? g : 0;
    pcm_state = st;
}

static void pcm_mix(uint32_t *out)
{
    int i, c = pwm_center;
    uint32_t silent = ((uint32_t)c << 16) | c;

    if (!voice.active || pcm_paused) {
        for (i = 0; i < PWM_BUF_SAMPLES; i++) out[i] = silent;
        return;
    }
    for (i = 0; i < PWM_BUF_SAMPLES; i++) {
        if (voice.active) {
            uint32_t n = voice.pos >> 16;
            int s = voice.data[n];
            if (n + 1 < (voice.end >> 16))  /* linear interpolation */
                s = (s << 8) + ((voice.data[n + 1] - s) * (int)((voice.pos >> 8) & 0xFF));
            else
                s <<= 8;
            int l = c + ((s >> 8) * pcm_gain_l >> PWM_GAIN_SHIFT);
            int r = c + ((s >> 8) * pcm_gain_r >> PWM_GAIN_SHIFT);
            out[i] = ((uint32_t)l << 16) | (uint32_t)r;
            voice.pos += voice.step;
            if (voice.pos >= voice.end) voice.active = 0;
        } else {
            out[i] = silent;
        }
    }
}

static void pwm_start_dma(void)
{
    DMA_SAR1 = (uint32_t)pwm_buf[pwm_bufidx];  /* SH-2 cache is write-through, so SDRAM is current */
    DMA_TCR1 = PWM_BUF_SAMPLES;
    /* dest fixed, src incr, longs, external request (PWM), interrupt on end, enabled */
    DMA_CHCR1 = 0x18E5;
    pwm_bufidx ^= 1;
}

void __attribute__((interrupt_handler)) slave_dma_isr(void)
{
    (void)DMA_CHCR1;            /* read TE, then clear it */
    DMA_CHCR1 = 0;
    pwm_start_dma();            /* play the buffer mixed last time */
    pcm_read_state();
    pcm_mix(pwm_buf[pwm_bufidx]);
}

__attribute__((optimize("Os"))) static void pwm_init(void)
{
    int cycle, s, i;

    if (DISPMODE & 0x8000)      /* NTSC */
        cycle = (((23011361 << 1) / PWM_RATE + 1) >> 1) + 1;
    else
        cycle = (((22801467 << 1) / PWM_RATE + 1) >> 1) + 1;
    pwm_center = cycle / 2;

    PWM_MONO = 1; PWM_MONO = 1; PWM_MONO = 1;
    PWM_CYCLE = cycle;
    PWM_CTRL = 0x0185;          /* timer 1, DREQ on timer, L->left, R->right */
    /* ramp up to the centre so there's no click; kept short (about 20 ms) so
       the sound starts while the screen is still black after boot */
    for (s = 1; s < pwm_center; s += 4)
        for (i = 0; i < 3; i++) {
            while (PWM_MONO & 0x8000) pause(16);     /* FIFO full */
            PWM_MONO = s;
        }

    pcm_state = COMM(14);       /* don't replay whatever is already there */
    voice.active = 0;
    pcm_gain_l = pcm_gain_r = vol_table[0] * 4;

    DMA_DMAOR = 1;
    DMA_SAR1 = 0;
    DMA_DAR1 = PWM_LR_ADDR;
    DMA_TCR1 = 0;
    DMA_CHCR1 = 0;
    DMA_DRCR1 = 0;
    DMA_VCR1 = 66;
    INT_IPRA = (INT_IPRA & 0xF0FF) | 0x0400;    /* DMA interrupt priority 4 */

    pwm_bufidx = 0;
    pcm_mix(pwm_buf[0]);
    pcm_mix(pwm_buf[1]);
    pwm_start_dma();
    __asm volatile("ldc %0,sr" : : "r"(0x30));  /* allow level 4 and up */
}

void slave_main(void)
{
    volatile shared_t *sh = SHARED;
    uint32_t seen;
    params_t p;
    int16_t loads = 0;

    while (sh->ready != READY_MAGIC) ;  /* master has cleared .bss by now */
    seen = 0;                   /* master set go = 0 before ready; frames it posts
                                   while pwm_init runs are picked up below */
    pwm_init();
    for (;;) {
        while (sh->go == seen) { ss_slave_poll(); pause(32); }   /* 3D special stage frames */
        seen = sh->go;
        p.c1 = sh->p[0]; p.c2 = sh->p[1]; p.c3 = sh->p[2]; p.mtn = sh->p[3];
        p.hills = sh->p[4]; p.cam = sh->p[5]; p.bgy = sh->p[6];
        p.mode = sh->p[7]; p.loads = sh->p[8];
        if (p.loads != loads) {     /* master put a new background in SDRAM */
            CACHE_PURGE();
            loads = p.loads;
        }
        render(&p, SPLIT_LINE, SCREEN_LINES, sh->p[N_PARAMS] & 1);
        sh->done = seen;
    }
}
