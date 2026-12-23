/*
 * 3D special stage, in the style of Knuckles' Chaotix (master SH-2).
 *
 * Sonic runs into the screen through a tube floating over the Sonic 1
 * special stage sky. He steers round the tube (left/right) and jumps
 * (A/B/C) to collect blue spheres and dodge bombs. With enough spheres by
 * the end of the track, the Chaos Emerald waits there; otherwise it's
 * "too bad". The 68000 side is _inc/ChaotixSS.asm.
 *
 * COMM registers while the stage runs (68000 view $A15120 + n):
 *   0  (68000) buttons held: Mega Drive pad bits (Up Dn L R B C A Start)
 *   2  (68000) low byte brightness 0-64, high byte VBlank counter
 *   4  (SH-2)  blue spheres collected
 *   6  (SH-2)  blue spheres needed
 *   8  (SH-2)  state: 1 running, 2 cleared, 3 failed, 4 finished and
 *              Green Hill data restored (the 68000 may leave)
 *  10  (SH-2)  events: low byte +1 per sphere, bits 8-11 +1 per bomb hit,
 *              bits 12-15 +1 per jump (the 68000 plays a sound when one changes)
 *  12  (68000) 0xFE00 | stage number while the stage runs
 * On entry, before COMM12 is set, the 68000 puts the ROM offsets of
 * ss_data.bin in COMM4/6 and of this SH-2 program in COMM8/10.
 *
 * The art (ss_data.bin, see 32X/ss/ss_data.py) is unpacked into the memory
 * of the Green Hill background map, which is copied back from ROM when the
 * stage ends.
 */
#include <stdint.h>

#define REG16(a)        (*(volatile uint16_t *)(a))
#define COMM(n)         REG16(0x20004020 + (n))
#define FBCTL_REG       REG16(0x2000410A)
#define FBCTL           REG16(0x2000410A)
#define DISPMODE        REG16(0x20004100)
#define CRAM            ((volatile uint16_t *)0x20004200)
#define FB8             ((volatile uint8_t *)0x24000200)   /* first picture line */
#define ROM(off)        ((const uint8_t *)(0x02000000 + (off)))

#define SCREEN_W        320
#define SCREEN_H        224
#ifndef VIEW_RINGS
#define VIEW_RINGS      17      /* rings drawn ahead of the camera */
#endif
#define LINE_BYTES      320

extern uint8_t bg_map[];        /* main.c's data, borrowed as scratch */
extern uint8_t bg_map_end[];
extern void ss_flip(void);      /* main.c */
extern void ss_wait_vblank(void);

/* -------------------------------------------------------------------------
 * Tables and fixed point
 * ---------------------------------------------------------------------- */
#include "ss_sin.h"             /* ss_sin[256]: sin * 16384 */

static inline int isin(int a) { return ss_sin[(a >> 8) & 255]; }   /* a: 65536 per turn */
static inline int icos(int a) { return ss_sin[((a >> 8) + 64) & 255]; }

static inline uint16_t be16(const uint8_t *p) { return (p[0] << 8) | p[1]; }
static inline uint32_t be32(const uint8_t *p) { return ((uint32_t)be16(p) << 16) | be16(p + 2); }

static int32_t divs(int32_t n, int32_t d)
{
    /* SH-2 hardware divider: 64/32 signed */
    volatile int32_t *dvsr = (volatile int32_t *)0xFFFFFF00;
    volatile int32_t *dvdnth = (volatile int32_t *)0xFFFFFF10;
    volatile int32_t *dvdntl = (volatile int32_t *)0xFFFFFF14;
    *dvsr = d;
    *dvdnth = n < 0 ? -1 : 0;
    *dvdntl = n;
    return *dvdntl;
}

/* -------------------------------------------------------------------------
 * Palette
 * ---------------------------------------------------------------------- */
#define PAL_BG          0       /* 1-15 */
#define PAL_TUBE        112     /* 8 depth levels x 2 stripe colours x 2 ring shades */
#define PAL_SONIC       32
#define PAL_SPHERE      48      /* 16 shades */
#define PAL_BOMB        64      /* 16 shades */
#define PAL_EMERALD     80      /* 16 shades */
#define PAL_SPIKE       96
#define PAL_SHADOW      97
#define PAL_NEAR        98      /* tube behind Sonic: one flat colour, no flashing checks */

/* The stage palette lives in the borrowed background area too, past the sky
   and Sonic frames (unpack() uses the first 81,280 bytes; Green Hill's map
   is 132,608 bytes, and that space stays reserved when LZ's is loaded). */
#define pal ((uint16_t *)(bg_map + 0x14000))
#include "bg_info.h"
#if 0x14000 + 512 > BG_MAP_BYTES
#error "the special stage's scratch doesn't fit in the background area"
#endif

static uint16_t rgb(int r, int g, int b)        /* 0-31 each */
{
    return (b << 10) | (g << 5) | r;
}

__attribute__((optimize("Os"))) static uint16_t mix(int r, int g, int b, int r2, int g2, int b2, int t, int n)
{
    return rgb(r + (r2 - r) * t / n, g + (g2 - g) * t / n, b + (b2 - b) * t / n);
}

/* Seven emeralds (Sonic 1's numbering: blue, yellow, pink, green, red, grey,
   then the new cyan one), drawn with Sonic 3's special stage sprites: 14
   sizes at Mars_SSEmeralds_Off in ROM (32X/tools/import_emeralds.py), each
   pixel a shade 1-5 from emerald_shades. */
#define NUM_STAGES      7
#define EMERALD_ROM_OFF 0x13C000        /* Mars_SSEmeralds_Off (32X/Equates.asm) */
#include "emerald_ss_pal.h"

/* Each emerald's stage has its own tube: light and dark stripe colours ... */
static const uint8_t tube_rgb[NUM_STAGES][6] = {
    {30, 18, 31, 14, 6, 26},    /* purple and pink */
    {31, 26, 8, 22, 12, 2},     /* gold */
    {31, 12, 20, 18, 3, 10},    /* magenta */
    {14, 30, 12, 4, 16, 6},     /* green */
    {31, 18, 6, 20, 6, 2},      /* orange */
    {8, 28, 26, 2, 14, 16},     /* teal */
    {12, 20, 31, 2, 6, 18},     /* blue (the seventh stage) */
};
/* ... and its own stripe pattern (which segments round the tube are light).
   Patterns only ever run along the tube, so running forward never flashes. */
static int tube_pat;
__attribute__((optimize("Os"))) static int stripe(int j)
{
    switch (tube_pat) {
    case 0:  return j & 1;              /* 16 narrow stripes */
    case 1:  return (j >> 1) & 1;       /* 8 wide */
    case 2:  return (j >> 2) & 1;       /* 4 very wide */
    case 3:  return (j & 3) != 0;       /* thin light lines on dark */
    case 4:  return (j & 3) == 0;       /* thin dark lines on light */
    default: return (j & 7) >= 3;       /* broad bands */
    }
}

__attribute__((optimize("Os"))) static void build_palette(const uint8_t *data, int stage)
{
    int i;
    const uint8_t *bgp = data + be32(data + 12), *sp = data + be32(data + 16);
    for (i = 0; i < 16; i++) {
        pal[PAL_BG + i] = be16(bgp + i * 2);
        pal[PAL_SONIC + i] = be16(sp + i * 2);
    }
    for (i = 0; i < 8; i++) {           /* fades towards the night sky with depth */
        /* stripes along the tube carry the contrast; the rings alternate
           only slightly, so running forward never strobes the screen */
        const uint8_t *t = tube_rgb[stage % NUM_STAGES];
        pal[PAL_TUBE + i * 4]     = mix(t[0], t[1], t[2], 0, 0, 10, i, 9);
        pal[PAL_TUBE + i * 4 + 1] = mix(t[0] * 9 / 10, t[1] * 9 / 10, t[2] * 9 / 10, 0, 0, 10, i, 9);
        pal[PAL_TUBE + i * 4 + 2] = mix(t[3], t[4], t[5], 0, 0, 10, i, 9);
        pal[PAL_TUBE + i * 4 + 3] = mix(t[3] * 9 / 10, t[4] * 9 / 10, t[5] * 9 / 10, 0, 0, 10, i, 9);
    }
    for (i = 0; i < 16; i++) {
        pal[PAL_SPHERE + i] = mix(14, 22, 31, 0, 2, 15, i, 15);
        pal[PAL_BOMB + i] = mix(20, 20, 22, 2, 2, 3, i, 15);
    }
    for (i = 0; i < 5; i++) {
        const uint8_t *c = emerald_shades[stage % NUM_STAGES][i];
        pal[PAL_EMERALD + 1 + i] = rgb(c[0], c[1], c[2]);
    }
    pal[PAL_SPIKE] = rgb(31, 8, 4);
    pal[PAL_SHADOW] = rgb(2, 0, 8);
    pal[PAL_NEAR] = rgb(22, 12, 28);    /* between the two nearest check colours */
}

static void load_cram(int bri)
{
    int i;
    for (i = 0; i < 256; i++) {
        int c = pal[i], r = c & 31, g = (c >> 5) & 31, b = (c >> 10) & 31;
        if (bri <= 32) {
            r = r * bri >> 5; g = g * bri >> 5; b = b * bri >> 5;
        } else {
            int w = bri - 32;
            r += (31 - r) * w >> 5; g += (31 - g) * w >> 5; b += (31 - b) * w >> 5;
        }
        CRAM[i] = (b << 10) | (g << 5) | r;
    }
}

/* -------------------------------------------------------------------------
 * Track and objects
 * ---------------------------------------------------------------------- */
#define MAX_RINGS       400
#define MAX_OBJS        480
#define SEGS            16      /* around the tube */
#define SEG_ANGLE       4096    /* 65536 / SEGS */

enum { OBJ_SPHERE = 1, OBJ_BOMB = 2, OBJ_EMERALD = 3 };

typedef struct {
    int8_t cx, cy;              /* curvature */
    uint16_t mask;              /* bit j: segment j of the tube is there */
} ring_t;

typedef struct {
    int16_t ring;
    uint8_t seg, type;
} obj_t;

/* The track, the objects and the per-CPU drawing scratch (rctx, below) live
   in the borrowed background area too, after the sky, Sonic frames and
   palette, so they don't take SDRAM away from the backgrounds. ss_run()
   clears them first. */
#define SCRATCH_OFF     0x14200
#define TRACK_OFF       SCRATCH_OFF
#define OBJS_OFF        ((TRACK_OFF + sizeof(ring_t) * MAX_RINGS + 15) & ~15)
#define RCTX_OFF        ((OBJS_OFF + sizeof(obj_t) * MAX_OBJS + 15) & ~15)
#define track           ((ring_t *)(bg_map + TRACK_OFF))
#define objs            ((obj_t *)(bg_map + OBJS_OFF))
/* alive_mem and obj_first live in the level renderer's row_key_mem (main.c),
   which isn't used while the stage runs (it is reset when the stage ends) */
extern uint32_t row_key_mem[2][224];
#define alive_mem ((uint8_t *)row_key_mem)
#define alive ((volatile uint8_t *)((uint32_t)alive_mem | 0x20000000))   /* shared by both SH-2s */
void *memcpy(void *d, const void *s, unsigned n)   /* gcc emits calls for struct copies */
{
    uint8_t *a = d; const uint8_t *b = s;
    while (n--) *a++ = *b++;
    return d;
}
static int nobjs, track_len, need, total_spheres;
#define SPHERES_NEEDED  45              /* every stage has 83-129 spheres */
#define obj_first ((int16_t *)((uint8_t *)row_key_mem + ((MAX_OBJS + 15) & ~15)))   /* objects of ring g: obj_first[g] .. obj_first[g+1]-1 */
_Static_assert(((MAX_OBJS + 15) & ~15) + 2 * (MAX_RINGS + 1) <= 2 * 224 * 4, "special stage tables do not fit in row_key_mem");

static uint32_t rng;
static int rnd(int n)
{
    rng = rng * 1103515245u + 12345u;
    return (int)((rng >> 16) % (uint32_t)n);
}

#define MASK_FULL       0xFFFF
#define MASK_HALF       0xF01F  /* segments 12-15 and 0-4: the bottom half and a bit */
#define MASK_WIDE       0xF83F

__attribute__((optimize("Os"))) static void add_obj(int ring, int seg, int type)
{
    if (nobjs >= MAX_OBJS || ring >= track_len) return;
    objs[nobjs].ring = ring;
    objs[nobjs].seg = seg & 15;
    objs[nobjs].type = type;
    alive[nobjs] = 1;
    nobjs++;
    if (type == OBJ_SPHERE) total_spheres++;
}

/* seg in the arc of a ring? */
__attribute__((optimize("Os"))) static int seg_ok(int ring, int seg)
{
    if (ring >= track_len) ring = track_len - 1;
    if (ring < 0) ring = 0;
    return (track[ring].mask >> (seg & 15)) & 1;
}

__attribute__((optimize("Os"))) static void make_stage(int stage)
{
    int r = 0, i;
    rng = 0x5EED0000u + stage * 7919u;
    nobjs = 0; total_spheres = 0;
    track_len = 360;                    /* every stage the same length */

    while (r < track_len) {
        int len = 24 + rnd(24), cx = 0, cy = 0, kind = rnd(6);
        uint16_t mask = r < 40 ? MASK_FULL : (rnd(3) == 0 ? MASK_HALF : rnd(2) ? MASK_WIDE : MASK_FULL);
        if (r >= 24) {
            if (kind <= 1) cx = (rnd(2) ? 1 : -1) * (2 + rnd(3));
            if (kind == 2 || kind == 3) cy = (rnd(2) ? 1 : -1) * (1 + rnd(2));
            if (kind == 3) cx = (rnd(2) ? 1 : -1) * 2;
        }
        for (i = 0; i < len && r + i < track_len; i++) {
            /* ease in and out of each bend */
            int k = i < 6 ? i : (len - i < 6 ? len - i : 6);
            track[r + i].cx = cx * k / 6;
            track[r + i].cy = cy * k / 6;
            track[r + i].mask = mask;
        }
        r += len;
    }

    /* objects: patterns every few rings, starting after a run-up */
    for (r = 20; r < track_len - 30; ) {
        int p = rnd(7), s = rnd(SEGS), j;
        if (!seg_ok(r, s)) s = 0;
        switch (p) {
        case 0: case 1:         /* a line of spheres */
            for (j = 0; j < 6; j++) add_obj(r + j * 2, s, OBJ_SPHERE);
            r += 14; break;
        case 2:                 /* zigzag */
            for (j = 0; j < 8; j++) {
                int t = s + ((j & 2) ? 1 : -1);
                add_obj(r + j * 2, seg_ok(r + j * 2, t) ? t : s, OBJ_SPHERE);
            }
            r += 18; break;
        case 3:                 /* a ring of spheres round the tube */
            for (j = 0; j < SEGS; j += 2)
                if (seg_ok(r, j)) add_obj(r, j, OBJ_SPHERE);
            r += 6; break;
        case 4:                 /* bombs across the floor, with a gap */
            for (j = -3; j <= 3; j++)
                if (j != (s & 3) - 1 && seg_ok(r, j)) add_obj(r, j, OBJ_BOMB);
            r += 8; break;
        case 5:                 /* spheres guarded by bombs: jump */
            add_obj(r, s, OBJ_BOMB);
            add_obj(r + 2, s, OBJ_SPHERE);
            add_obj(r + 4, s, OBJ_SPHERE);
            add_obj(r + 6, s, OBJ_BOMB);
            r += 10; break;
        default:                /* a few loose bombs */
            for (j = 0; j < 3; j++) {
                int t = rnd(SEGS);
                if (seg_ok(r + j * 3, t)) add_obj(r + j * 3, t, OBJ_BOMB);
            }
            r += 10; break;
        }
    }
    need = SPHERES_NEEDED;              /* the same target in every stage */
    if (need > total_spheres) need = total_spheres;
    add_obj(track_len - 10, 0, OBJ_EMERALD);

    /* sort by ring (patterns already come in order; this keeps it so) and index */
    for (i = 1; i < nobjs; i++) {
        obj_t o = objs[i];
        int j = i;
        while (j > 0 && objs[j - 1].ring > o.ring) { objs[j] = objs[j - 1]; j--; }
        objs[j] = o;
    }
    for (r = 0, i = 0; r <= track_len; r++) {
        while (i < nobjs && objs[i].ring < r) i++;
        obj_first[r] = i;
    }
    for (; r <= MAX_RINGS; r++) obj_first[r] = nobjs;
}

/* -------------------------------------------------------------------------
 * Drawing
 * ---------------------------------------------------------------------- */
static uint8_t *bgpix;          /* 512x128, one byte per pixel (scratch) */
typedef struct { int w, h; const uint8_t *pix; } sprite_t;
#define SONIC_RUN       8       /* running frames, then 2 ball frames */
static sprite_t sonic[SONIC_RUN + 2];
static uint8_t *sonic_pix;      /* scratch copy, colours already offset */

static volatile uint8_t *fb_line(int y) { return FB8 + y * LINE_BYTES; }

/* Each SH-2 draws its own band of lines: master 0-111, slave 112-223.
   Everything below clips to [clip_y0, clip_y1), and keeps its scratch in
   the per-CPU slot. */
#ifndef SPLIT_Y
#define SPLIT_Y         80
#endif
typedef struct {
    int y0, y1;
    int16_t xl[SCREEN_H], xr[SCREEN_H];
    int16_t rsx[VIEW_RINGS + 3][16], rsy[VIEW_RINGS + 3][16];
    int16_t rz[VIEW_RINGS + 3], rcx[VIEW_RINGS + 3], rcy[VIEW_RINGS + 3], rrad[VIEW_RINGS + 3], rg[VIEW_RINGS + 3];
} rctx_t;
#define rctx            ((rctx_t *)(bg_map + RCTX_OFF))
#define SCRATCH_END     (RCTX_OFF + sizeof(rctx_t) * 2)
/* Which slot is ours: the slave's stack lives above 0x0603F800, the
   master's below it (a shared pointer would race between the two caches). */
static inline rctx_t *cur_rctx(void)
{
    uint32_t sp;
    __asm volatile("mov r15,%0" : "=r"(sp));
    return &rctx[sp > 0x0603F800u];
}
#define R (cur_rctx())

/* Sky, in the rectangle x0..x1 (multiples of 4), y0..y1 (exclusive ends). */
static void draw_background(int bx, int by, int x0, int x1, int y0, int y1)
{
    rctx_t *const rc = R;
    int y, j;
    bx &= 511 & ~3;
    if (y0 < rc->y0) y0 = rc->y0;
    if (y1 > rc->y1) y1 = rc->y1;
    if (x0 < 0) x0 = 0;
    if (x1 > SCREEN_W) x1 = SCREEN_W;
    x0 &= ~3; x1 = (x1 + 3) & ~3;
    for (y = y0; y < y1; y++) {
        const uint32_t *src = (const uint32_t *)(bgpix + ((y + by) & 127) * 512);
        volatile uint32_t *dst = (volatile uint32_t *)fb_line(y);
        int q = ((bx + x0) >> 2) & 127;
        for (j = x0 >> 2; j < x1 >> 2; j++) {
            dst[j] = src[q];
            q = (q + 1) & 127;
        }
    }
}

/* Horizontal span x0..x1 (inclusive) of colour c on line y, already clipped. */
static void span(int y, int x0, int x1, uint8_t c)
{
    volatile uint8_t *p = fb_line(y) + x0;
    int n = x1 - x0 + 1;
    uint32_t c4 = c * 0x01010101u;
#ifdef SS_NOSPAN
    return;
#endif
    if ((uint32_t)p & 1) { *p++ = c; n--; }
    if (n >= 2 && ((uint32_t)p & 2)) { *(volatile uint16_t *)p = c4; p += 2; n -= 2; }
    while (n >= 4) { *(volatile uint32_t *)p = c4; p += 4; n -= 4; }
    if (n >= 2) { *(volatile uint16_t *)p = c4; p += 2; n -= 2; }
    if (n > 0) *p = c;
}

/* Fill a convex polygon (screen coordinates, integers): walk the two chains
   down from the top vertex together, one span per line, in one pass. */
static void fill_poly(const int *px, const int *py, int n, uint8_t c)
{
    rctx_t *const rc = R;
    int i, t = 0, ymin = py[0], ymax = py[0], y, ylo, yhi;
    int ia, ib, ea, eb, left_a = n, left_b = n;
    int32_t xa = 0, dxa = 0, xb = 0, dxb = 0;
    for (i = 1; i < n; i++) {
        if (py[i] < ymin) { ymin = py[i]; t = i; }
        if (py[i] > ymax) ymax = py[i];
    }
    ylo = ymin < rc->y0 ? rc->y0 : ymin;
    yhi = ymax > rc->y1 - 1 ? rc->y1 - 1 : ymax;
    if (ylo > yhi) return;
    ia = ib = t;
    ea = eb = ymin - 1;         /* y where the current edge ends: none yet */
    for (y = ylo; y <= yhi; y++) {
        int a, b;
        while (y > ea && left_a > 0) {          /* chain a: forwards */
            int j = ia + 1 == n ? 0 : ia + 1, y0 = py[ia], y1 = py[j];
            left_a--;
            if (y1 >= y) {
                if (y1 == y0) { xa = px[j] << 12; dxa = 0; }
                else {
                    dxa = divs((px[j] - px[ia]) << 12, y1 - y0);
                    xa = (px[ia] << 12) + dxa * (y - y0);
                }
                ea = y1;
            }
            ia = j;
        }
        while (y > eb && left_b > 0) {          /* chain b: backwards */
            int j = ib == 0 ? n - 1 : ib - 1, y0 = py[ib], y1 = py[j];
            left_b--;
            if (y1 >= y) {
                if (y1 == y0) { xb = px[j] << 12; dxb = 0; }
                else {
                    dxb = divs((px[j] - px[ib]) << 12, y1 - y0);
                    xb = (px[ib] << 12) + dxb * (y - y0);
                }
                eb = y1;
            }
            ib = j;
        }
        a = xa >> 12; b = xb >> 12;
        if (a > b) { int s = a; a = b; b = s; }
        a &= ~1; b |= 1;                        /* whole pixel pairs: word writes */
        if (a < 0) a = 0;
        if (b > SCREEN_W - 1) b = SCREEN_W - 1;
        if (a <= b) span(y, a, b, c);
        xa += dxa; xb += dxb;
    }
}

/* Shaded ball: lit from the top left. base = first of 16 shades. */
static void draw_ball(int cx, int cy, int r, int base, int spikes)
{
    rctx_t *const rc = R;
    int y, x, r2 = r * r, hx = cx - r / 3, hy = cy - r / 3, k;
    int scale;
    if (r < 1) r = 1;
    if (cx + r < 0 || cx - r >= SCREEN_W || cy + r < rc->y0 || cy - r >= rc->y1) return;
    scale = divs(15 << 8, (r * r * 16) / 9 + 1);  /* shade = d2 * scale >> 8 */
    if (spikes) {
        int s = r + r / 2;
        for (k = -1; k <= 1; k++) {
            if (cy + k >= 0 && cy + k < SCREEN_H) {
                int a = cx - s, b = cx + s;
                if (a < 0) a = 0;
                if (b > SCREEN_W - 1) b = SCREEN_W - 1;
                if (a <= b) span(cy + k, a, b, PAL_SPIKE);
            }
        }
        for (y = cy - s; y <= cy + s; y++) {
            if (y < rc->y0 || y >= rc->y1) continue;
            for (k = -1; k <= 1; k++)
                if (cx + k >= 0 && cx + k < SCREEN_W) fb_line(y)[cx + k] = PAL_SPIKE;
        }
    }
    {
        int w = 0;
        for (y = -r; y <= r; y++) {
            int sy = cy + y, w2 = r2 - y * y, xa, xb, dy2, ddx;
            int32_t d2;
            volatile uint8_t *p;
            /* half width of this row; it changes by little from the last */
            while (w > 0 && w * w > w2) w--;
            while ((w + 1) * (w + 1) <= w2) w++;
            if (sy < rc->y0 || sy >= rc->y1) continue;
            xa = cx - w; xb = cx + w;
            if (xa < 0) xa = 0;
            if (xb > SCREEN_W - 1) xb = SCREEN_W - 1;
            if (xa > xb) continue;
            p = fb_line(sy);
            dy2 = (sy - hy) * (sy - hy);
            ddx = xa - hx;
            d2 = ddx * ddx + dy2;               /* distance to the highlight, squared */
#define BALL_PIX(v) do { int s_ = (d2 * scale) >> 8; v = base + (s_ > 15 ? 15 : s_); \
                         d2 += 2 * ddx + 1; ddx++; } while (0)
            x = xa;
            if (x & 1) { int v; BALL_PIX(v); p[x] = v; x++; }
            for (; x + 1 <= xb; x += 2) {       /* two pixels per write */
                int v0, v1;
                BALL_PIX(v0); BALL_PIX(v1);
                *(volatile uint16_t *)(p + x) = (v0 << 8) | v1;
            }
            if (x == xb) { int v; BALL_PIX(v); p[x] = v; }
#undef BALL_PIX
        }
    }
}

static void draw_emerald(int cx, int cy, int r, int spin)
{
    /* pick the frame nearest the size (26 units across at this distance) */
    rctx_t *const rc = R;
    const uint8_t *e = ROM(EMERALD_ROM_OFF);
    int n = (e[0] << 8) | e[1], f, best = 0, bd = 1 << 30, w, h, x0, y0, i, j;
    const uint8_t *pix;
    (void)spin;
    for (f = 0; f < n; f++) {
        int d = e[2 + f * 6 + 1] - 2 * r;
        if (d < 0) d = -d;
        if (d < bd) { bd = d; best = f; }
    }
    w = e[2 + best * 6]; h = e[2 + best * 6 + 1];
    pix = e + ((e[2 + best * 6 + 2] << 24) | (e[2 + best * 6 + 3] << 16) | (e[2 + best * 6 + 4] << 8) | e[2 + best * 6 + 5]);
    if (2 * r > h + 4) {                /* nearer than the biggest frame: scale it up */
        int s = 2 * r;
        x0 = cx - s * w / h / 2; y0 = cy - s / 2;
        for (j = 0; j < s; j++) {
            int sy = y0 + j;
            const uint8_t *src = pix + (j * h / s) * w;
            volatile uint8_t *p;
            int sw = s * w / h;
            if (sy < rc->y0 || sy >= rc->y1) continue;
            p = fb_line(sy);
            for (i = 0; i < sw; i++) {
                int sx = x0 + i, v = src[i * h / s];
                if (v && sx >= 0 && sx < SCREEN_W) p[sx] = PAL_EMERALD + v;
            }
        }
        return;
    }
    x0 = cx - w / 2; y0 = cy - h / 2;
    for (j = 0; j < h; j++) {
        int sy = y0 + j;
        const uint8_t *src = pix + j * w;
        volatile uint8_t *p;
        if (sy < rc->y0 || sy >= rc->y1) continue;
        p = fb_line(sy);
        for (i = 0; i < w; i++) {
            int sx = x0 + i, v = src[i];
            if (v && sx >= 0 && sx < SCREEN_W) p[sx] = PAL_EMERALD + v;
        }
    }
}

static void draw_sprite(const sprite_t *s, int x, int y)  /* x centre, y bottom */
{
    rctx_t *const rc = R;
    int i, j, x0 = x - s->w / 2, y0 = y - s->h;
    for (j = 0; j < s->h; j++) {
        int sy = y0 + j;
        const uint8_t *src = s->pix + j * s->w;
        volatile uint8_t *p;
        if (sy < rc->y0 || sy >= rc->y1) continue;
        p = fb_line(sy);
        for (i = 0; i < s->w; i++) {
            int sx = x0 + i;
            if (src[i] && sx >= 0 && sx < SCREEN_W) p[sx] = src[i];
        }
    }
}

/* -------------------------------------------------------------------------
 * The stage
 * ---------------------------------------------------------------------- */
#define RING_LEN        64      /* depth units between rings */
#ifndef VIEW_RINGS
#define VIEW_RINGS      17
#endif
#define TUBE_R          96
#define CAM_DROP        44      /* camera sits this far below the tube centre */
#define CAM_BACK        100     /* and this far behind Sonic */
#define FOCAL           150
#define CX              160
#define CY              92
#define Z_NEAR          20

static int32_t pos;             /* Sonic's place on the track, rings in 16.16 */
static int32_t speed;
static int angle, avel;         /* round the tube: 65536 per turn, 0 = bottom */
static int height, vheight;     /* jump, depth units in 8.8 */
#define MAX_HITS        3       /* third bomb ends the stage */
static int bomb_hits, falling;
static int spheres, events_s, events_b, events_j, hurt, anim, state, finish_timer, emerald_spin;
static int bgx, bgy;

/* What a frame needs, handed to the slave through cache-through memory. */
typedef struct {
    int32_t pos;
    int angle, height, anim, hurt, state, finish_timer, emerald_spin, spheres, bgx, bgy, hits;
    int split;                  /* master draws lines 0..split-1, the slave the rest */
    uint32_t frame, done, gen, quit;
} view_t;
static view_t view_mem __attribute__((aligned(16)));
#define VIEW ((volatile view_t *)((uint32_t)&view_mem | 0x20000000))
#define CACHE_PURGE() do { *(volatile uint8_t *)0xFFFFFE92 = 0x10; *(volatile uint8_t *)0xFFFFFE92 = 0x11; } while (0)

typedef struct { int32_t x, y; } vec_t;

static void project_ring(int ring_z, int32_t ox, int32_t oy, int *sx, int *sy, int *rad)
{
    /* ox/oy: tube centre relative to the camera axis, already rotated */
    int32_t inv = divs(FOCAL << 16, ring_z);            /* 16.16 */
    *sx = CX + ((ox * inv) >> 16);
    *sy = CY + (((oy - CAM_DROP) * inv) >> 16);
    *rad = (TUBE_R * inv) >> 16;
}

static void game_step(uint16_t held, uint16_t pressed)
{
    int32_t old = pos;
    int i, seg_now, seg_try, ring;

    if (state != 1) {
        if (finish_timer) finish_timer--;
        if (falling) { height += vheight; vheight -= 80; }   /* keep dropping */
        speed -= speed >> 4;                    /* coast to a stop */
        pos += speed;
        if (pos > ((int32_t)(track_len - 3) << 16)) pos = (int32_t)(track_len - 3) << 16;
        emerald_spin += 1200;
        return;
    }

    /* steering */
    if (held & 0x04) avel -= 60;
    if (held & 0x08) avel += 60;
    avel = avel * 7 / 8;
    if (avel > 900) avel = 900;
    if (avel < -900) avel = -900;
    ring = pos >> 16;
    seg_now = ((angle + SEG_ANGLE / 2) >> 12) & 15;
    (void)seg_try;
    if (!falling) angle = (angle + avel) & 0xFFFF;   /* free to run off an open edge */
    seg_now = ((angle + SEG_ANGLE / 2) >> 12) & 15;

    /* jumping, and falling where there's no tube under Sonic */
    if (height == 0 && !falling && !seg_ok(ring, seg_now)) falling = 1;
    if (height == 0 && !falling && (pressed & 0x70)) { vheight = 7 << 8; events_j++; }
    if (height > 0 || vheight > 0 || falling) {
        height += vheight;
        vheight -= 80;
        if (height <= 0 && !falling) {
            if (seg_ok(ring, seg_now)) { height = 0; vheight = 0; }
            else falling = 1;                   /* came down over a gap */
        }
        if (falling && height < -(60 << 8)) {   /* gone: stage over */
            state = 3;
            finish_timer = 120;
            return;
        }
    }

    /* running */
    if (hurt) { hurt--; if (speed > 0x2000) speed -= 0x200; }
    else if (speed < 0x3800) speed += 0x20;
    pos += speed;
    anim += speed >> 6;

    /* collisions with what we passed */
    {
    int g0 = (old >> 16) - 1, g1 = (pos >> 16) + 1;
    if (g0 < 0) g0 = 0;
    if (g1 > track_len) g1 = track_len;
    for (i = obj_first[g0]; i < obj_first[g1]; i++) {
        int32_t oz = ((int32_t)objs[i].ring << 16) + 0x8000;
        int d;
        if (!alive[i] || oz <= old || oz > pos) continue;
        d = (int16_t)(objs[i].seg * SEG_ANGLE - angle);
        if (d < 0) d = -d;
        if (objs[i].type == OBJ_EMERALD) {
            alive[i] = 0;
            state = spheres >= need ? 2 : 3;
            finish_timer = 120;
            continue;
        }
        if (d > 2600) continue;
        if (falling) continue;
        if (objs[i].type == OBJ_SPHERE && height < (40 << 8)) {
            alive[i] = 0; spheres++; events_s++;
        } else if (objs[i].type == OBJ_BOMB && height < (20 << 8) && !hurt) {
            alive[i] = 0; events_b++;
            if (++bomb_hits >= MAX_HITS) {      /* out of chances */
                state = 3;
                finish_timer = 120;
                hurt = 40;
                break;
            }
            spheres -= 5;
            if (spheres < 0) spheres = 0;
            hurt = 40;
            vheight = 4 << 8;
            if (height == 0) height = 1;
        }
    }
    }
    if ((pos >> 16) >= track_len - 2) {         /* ran off the end */
        state = 3;
        finish_timer = 120;
    }
}

static int fog_level(int z)
{
    int l = z / (RING_LEN * VIEW_RINGS / 8);
    return l > 7 ? 7 : l;
}

static void render_frame(const view_t *v, int cpu)
{
    rctx_t *const rc = R;
    int32_t cam = ((v->pos >> 8) * RING_LEN >> 8) - CAM_BACK;   /* depth units */
    int first = cam / RING_LEN + 1, k, j, n = 0, allfull = 1;
    int32_t xoff = 0, yoff = 0, dx = 0, dy = 0;
    int angle = v->angle;
    int ca = icos(angle), sa = isin(angle);

    rctx[cpu].y0 = cpu ? v->split : 0;
    rctx[cpu].y1 = cpu ? SCREEN_H : v->split;

    /* project the rings ahead */
    for (k = 0; k < VIEW_RINGS + 3; k++) {
        /* starts one ring behind the first visible one, pulled up to the
           near plane, so the tube always covers the bottom of the screen */
        int g = first - 1 + k, z = g * RING_LEN - cam, rad, sx, sy;
        int32_t ox, oy;
        if (g >= track_len) break;
        if (g < 0) continue;
        dx += track[g].cx; dy += track[g].cy;
        xoff += dx; yoff += dy;
        if (z < Z_NEAR) z = Z_NEAR;
        if (track[g].mask != MASK_FULL) allfull = 0;
        /* rotate the bend offsets with the tube */
        ox = (xoff * ca - yoff * sa) >> 14;
        oy = (xoff * sa + yoff * ca) >> 14;
        project_ring(z, ox, oy, &sx, &sy, &rad);
        rc->rz[n] = z; rc->rcx[n] = sx; rc->rcy[n] = sy; rc->rrad[n] = rad; rc->rg[n] = g;
        for (j = 0; j < SEGS; j++) {
            int a = j * SEG_ANGLE - SEG_ANGLE / 2 - angle;
            rc->rsx[n][j] = sx + ((rad * isin(a)) >> 14);
            rc->rsy[n][j] = sy + ((rad * icos(a)) >> 14);
        }
        n++;
    }

#ifdef SS_CHECKBG
    for (k = rc->y0; k < rc->y1; k++) span(k, 0, SCREEN_W - 1, 255);
#endif
#ifndef SS_NOBG
    /* inside a closed tube only the far opening shows the sky */
    if (allfull && n > 1) {
        int r = rc->rrad[n - 1] + 2;
        draw_background(v->bgx, v->bgy, rc->rcx[n - 1] - r, rc->rcx[n - 1] + r,
                        rc->rcy[n - 1] - r, rc->rcy[n - 1] + r + 1);
    } else {
        /* the sky only shows through the open segments and the far
           opening: draw it in the box around those, not the whole screen */
        int bx0 = SCREEN_W, bx1 = 0, by0 = SCREEN_H, by1 = 0;
        for (k = 0; k + 1 < n; k++) {
            uint16_t open = ~track[rc->rg[k]].mask;
            if (!open) continue;
            for (j = 0; j < SEGS; j++) {
                int jn = (j + 1) & 15, q;
                if (!((open >> j) & 1)) continue;
                for (q = 0; q < 4; q++) {
                    int kk = k + (q >> 1), jj = (q & 1) ? jn : j;
                    int x = rc->rsx[kk][jj], y = rc->rsy[kk][jj];
                    if (x < bx0) bx0 = x;
                    if (x > bx1) bx1 = x;
                    if (y < by0) by0 = y;
                    if (y > by1) by1 = y;
                }
            }
        }
        if (n > 0) {
            int r = rc->rrad[n - 1] + 2, cx = rc->rcx[n - 1], cy = rc->rcy[n - 1];
            if (cx - r < bx0) bx0 = cx - r;
            if (cx + r > bx1) bx1 = cx + r;
            if (cy - r < by0) by0 = cy - r;
            if (cy + r > by1) by1 = cy + r;
        } else {
            bx0 = 0; bx1 = SCREEN_W; by0 = 0; by1 = SCREEN_H;
        }
        if (bx0 <= bx1 && by0 <= by1)
            draw_background(v->bgx, v->bgy, bx0 - 1, bx1 + 2, by0 - 1, by1 + 2);
    }
#endif

    /* far to near: tube bands, then that band's objects */
    for (k = n - 2; k >= 0; k--) {
        int g = rc->rg[k], fl = fog_level(rc->rz[k + 1]), i;
        /* level with and behind Sonic, the rings don't alternate at all */
        int near = rc->rz[k] < CAM_BACK;
        int ylo = rc->rcy[k + 1] - rc->rrad[k + 1], yhi = rc->rcy[k] + rc->rrad[k];
        if (rc->rcy[k] - rc->rrad[k] < ylo) ylo = rc->rcy[k] - rc->rrad[k];
        if (rc->rcy[k + 1] + rc->rrad[k + 1] > yhi) yhi = rc->rcy[k + 1] + rc->rrad[k + 1];
        if (yhi >= rc->y0 && ylo < rc->y1) {
            /* far bands are small: draw them with 8 or 4 wider quads */
            int step = rc->rrad[k] < 14 ? 4 : rc->rrad[k] < 30 ? 2 : 1, sh = step >> 1;
            uint16_t mask = track[g].mask;
            for (j = 0; j < SEGS; j += step) {
                int px[8], py[8], j2 = (j + step) & 15, q, np;
                uint16_t want = ((1 << step) - 1) << j;
                if ((mask & want) != want) {
                    if (step == 1 || !(mask & want)) continue;
                    /* partly open: fall back to single segments */
                    {
                        int jj;
                        for (jj = j; jj < j + step; jj++) {
                            int jn = (jj + 1) & 15;
                            if (!((mask >> jj) & 1)) continue;
                            px[0] = rc->rsx[k][jj];      py[0] = rc->rsy[k][jj];
                            px[1] = rc->rsx[k][jn];      py[1] = rc->rsy[k][jn];
                            px[2] = rc->rsx[k + 1][jn];  py[2] = rc->rsy[k + 1][jn];
                            px[3] = rc->rsx[k + 1][jj];  py[3] = rc->rsy[k + 1][jj];
#ifndef SS_NOTUBE
                            fill_poly(px, py, 4, PAL_TUBE + fl * 4 + stripe(jj) * 2 + (near ? 0 : (g & 1)));
#endif
                        }
                    }
                    continue;
                }
                /* near edge follows every vertex of ring k, so it meets the
                   finer band in front of it without gaps */
                for (q = 0, np = 0; q <= step; q++, np++) {
                    px[np] = rc->rsx[k][(j + q) & 15]; py[np] = rc->rsy[k][(j + q) & 15];
                }
                px[np] = rc->rsx[k + 1][j2]; py[np] = rc->rsy[k + 1][j2]; np++;
                px[np] = rc->rsx[k + 1][j];  py[np] = rc->rsy[k + 1][j];  np++;
#ifndef SS_NOTUBE
                fill_poly(px, py, np, PAL_TUBE + fl * 4 +
                          (step > 1 && (tube_pat == 0 || tube_pat >= 3) ? (j >> sh) & 1 : stripe(j)) * 2 + (near ? 0 : (g & 1)));
#endif
            }
        }
        for (i = obj_first[g]; i < obj_first[g + 1]; i++) {
            int a, z, sx, sy, r, lift;
            if (!alive[i] || rc->rz[k] <= Z_NEAR) continue;   /* behind the camera */
            z = (rc->rz[k] + rc->rz[k + 1]) >> 1;
            a = objs[i].seg * SEG_ANGLE - angle;
            if (objs[i].type == OBJ_EMERALD) {
                if (v->spheres < need) continue;
                lift = TUBE_R - 30;
                r = divs(26 * FOCAL, z);
            } else {
                lift = TUBE_R - 14;
                r = divs(13 * FOCAL, z);
            }
            sx = ((rc->rcx[k] + rc->rcx[k + 1]) >> 1) + divs(((lift * isin(a)) >> 14) * FOCAL, z);
            sy = ((rc->rcy[k] + rc->rcy[k + 1]) >> 1) + divs(((lift * icos(a)) >> 14) * FOCAL, z);
            if (objs[i].type == OBJ_SPHERE) draw_ball(sx, sy, r, PAL_SPHERE, 0);
            else if (objs[i].type == OBJ_BOMB) draw_ball(sx, sy, r, PAL_BOMB, 1);
            else draw_emerald(sx, sy, r, v->emerald_spin);
        }
    }

    /* bomb hits left, top right: a bomb for each chance, a red X once used */
    if (rc->y0 < 24) {
        int b;
        for (b = 0; b < MAX_HITS; b++) {
            int bx = 312 - 8 - (MAX_HITS - 1 - b) * 20, by = 12;
            if (b < MAX_HITS - v->hits)
                draw_ball(bx, by, 6, PAL_BOMB, 1);
            else {
                int t, yy;
                for (t = -5; t <= 5; t++)
                    for (yy = 0; yy < 2; yy++) {
                        int y1 = by + t + yy, y2 = by - t + yy;
                        if (y1 >= rc->y0 && y1 < rc->y1) fb_line(y1)[bx + t] = PAL_SPIKE;
                        if (y2 >= rc->y0 && y2 < rc->y1) fb_line(y2)[bx + t] = PAL_SPIKE;
                    }
            }
        }
    }

    /* Sonic, on the floor at his own depth */
    {
        int zp = CAM_BACK, floor_y = CY + ((TUBE_R - CAM_DROP) * FOCAL) / zp;
        int lift = (v->height >> 8) * FOCAL / zp;
        const sprite_t *s = v->height ? &sonic[SONIC_RUN + ((v->anim >> 9) & 1)] : &sonic[(v->anim >> 10) & (SONIC_RUN - 1)];
        if (v->state == 1 || v->finish_timer > 60 || v->height < 0)
            if (!(v->hurt & 2))
                draw_sprite(s, CX, floor_y + 4 - lift);
    }
}

/* Slave side: called from its idle loop.  Draws the bottom half of each
   frame the master posts. */
static uint32_t slave_frame, slave_gen;
void ss_slave_poll(void)
{
    volatile view_t *V = VIEW;
    view_t lv;
    uint32_t f = V->frame;
    if (f == slave_frame) return;
    if (V->gen != slave_gen) {          /* new stage: drop stale track/bg lines */
        CACHE_PURGE();
        slave_gen = V->gen;
    }
    if (V->quit) {                      /* stage over: master restores bg_map next */
        CACHE_PURGE();
        slave_frame = f;
        V->done = f;
        return;
    }
    lv.pos = V->pos; lv.angle = V->angle; lv.height = V->height; lv.anim = V->anim;
    lv.hurt = V->hurt; lv.state = V->state; lv.finish_timer = V->finish_timer;
    lv.emerald_spin = V->emerald_spin; lv.spheres = V->spheres; lv.hits = V->hits;
    lv.bgx = V->bgx; lv.bgy = V->bgy; lv.split = V->split;
    render_frame(&lv, 1);
    slave_frame = f;
    V->done = f;
}

static int split = SPLIT_Y;
static void post_frame(volatile view_t *V)
{
    view_t lv;
    lv.pos = pos; lv.angle = angle; lv.height = height; lv.anim = anim;
    lv.hurt = hurt; lv.state = state; lv.finish_timer = finish_timer;
    lv.emerald_spin = emerald_spin; lv.spheres = spheres; lv.hits = bomb_hits; lv.bgx = bgx; lv.bgy = bgy;
    V->pos = pos; V->angle = angle; V->height = height; V->anim = anim;
    V->hurt = hurt; V->state = state; V->finish_timer = finish_timer;
    V->emerald_spin = emerald_spin; V->spheres = spheres; V->hits = bomb_hits; V->bgx = bgx; V->bgy = bgy;
    lv.split = V->split = split;
    V->frame = V->frame + 1;
    render_frame(&lv, 0);
    /* move the split line towards whichever CPU finished first */
    if (V->done == V->frame) { if (split > 32) split -= 4; }     /* slave idle: give it more */
    else {
        while (V->done != V->frame) { int z; for (z = 0; z < 16; z++) __asm volatile("nop"); }
        if (split < SCREEN_H - 32) split += 4;
    }
}

static void unpack(uint32_t data_off)
{
    const uint8_t *d = ROM(data_off);
    const uint8_t *tiles = d + be32(d + 4), *map = d + be32(d + 8), *ft = d + be32(d + 20);
    int tx, ty, y, x, f, total = 0;

    bgpix = bg_map;
    for (ty = 0; ty < 16; ty++)
        for (tx = 0; tx < 64; tx++) {
            const uint8_t *t = tiles + be16(map + (ty * 64 + tx) * 2) * 64;
            for (y = 0; y < 8; y++)
                for (x = 0; x < 8; x++)
                    bgpix[(ty * 8 + y) * 512 + tx * 8 + x] = t[y * 8 + x];
        }
    sonic_pix = bg_map + 512 * 128;
    for (f = 0; f < SONIC_RUN + 2; f++) {
        int w = be16(ft + f * 8), h = be16(ft + f * 8 + 2), i;
        const uint8_t *src = d + be32(ft + f * 8 + 4);
        sonic[f].w = w; sonic[f].h = h; sonic[f].pix = sonic_pix + total;
        for (i = 0; i < w * h; i++)
            sonic_pix[total + i] = src[i] ? PAL_SONIC + src[i] : 0;
        total += (w * h + 3) & ~3;
    }
    build_palette(d, 0);
}

void ss_run(int stage)
{
    uint32_t data_off = ((uint32_t)COMM(4) << 16) | COMM(6);
    uint32_t prog_off = *(const uint32_t *)ROM(0x3D4);  /* the 32X header's copy of where the program is */
    uint16_t held = 0, last = 0;
    int bri = -1, lastvb, i, lock, overruns, spare;
    volatile view_t *V = VIEW;

    DISPMODE = 0;               /* blank while we set up */
    _Static_assert(SCRATCH_END <= BG_MAP_BYTES, "special stage scratch doesn't fit in the background area");
    for (i = SCRATCH_OFF; i < (int)SCRATCH_END; i += 4) *(uint32_t *)(bg_map + i) = 0;
    unpack(data_off);
    tube_pat = stage % 6;               /* six stripe patterns; stage 7 reuses the first */
    build_palette(ROM(data_off), stage);
#ifdef SS_CHECKBG
    pal[255] = 0x7C1F;
#endif
    make_stage(stage);
    pos = 0; speed = 0x2400; angle = 0; avel = 0; height = vheight = 0;
    spheres = events_s = events_b = events_j = hurt = anim = bomb_hits = falling = 0; emerald_spin = 0;
    bgx = 0; bgy = 0; finish_timer = 0;
    state = 1;
    COMM(4) = 0; COMM(6) = need; COMM(10) = 0;
    V->quit = 0;
    V->gen = V->gen + 1;
    COMM(8) = 1;
    lastvb = COMM(2) >> 8;

    lock = 2; overruns = 0; spare = 0;
    while ((COMM(12) >> 8) == 0xFE) {
        int vb = COMM(2) >> 8, steps = (vb - lastvb) & 0xFF, nb, took;
        /* Steady rate: a new picture every `lock` VBlanks, each moving the
           stage on by the same amount, so the speed looks even even when
           some pictures take longer to draw than others. */
        if (steps < lock) { for (i = 0; i < 400; i++) __asm volatile("nop"); continue; }
        if (steps > 4) steps = 4;
        lastvb = vb;
        for (i = 0; i < steps; i++) {
            uint16_t p;
            held = COMM(0);
            p = held & ~last;
            last = held;
            game_step(held, p);
        }
        /* the sky drifts with the bends and the turning */
        {
            int g = pos >> 16;
            if (g < track_len) bgx += track[g].cx;
            bgx = (bgx + (avel >> 6)) & 0x7FFF;
            bgy = (bgy + (track[g < track_len ? g : 0].cy)) & 127;
        }
        post_frame(V);
        nb = COMM(2) & 0xFF;
        COMM(4) = spheres;
        COMM(10) = ((events_j & 15) << 12) | ((events_b & 15) << 8) | (events_s & 0xFF);
        if (state != 1 && finish_timer == 0) COMM(8) = state;
        /* VBlanks that went by while this picture was drawn. It shows at
           the next VBlank, so it is on time if that is under `lock`. If
           pictures keep missing their slot, show them less often; if they
           have had a whole VBlank to spare for about 3 seconds, try more
           often again. */
        took = ((COMM(2) >> 8) - vb) & 0xFF;
        /* hold the picture back until its slot, so each one stays up for
           the same time (ss_flip swaps at the next VBlank) */
        while ((((COMM(2) >> 8) - vb) & 0xFF) < lock - 1 && (COMM(12) >> 8) == 0xFE)
            for (i = 0; i < 400; i++) __asm volatile("nop");
        /* the 68000 bumps its count during a VBlank: let that VBlank end,
           so the swap always lands on the next one */
        while (FBCTL_REG & 0x8000)
            for (i = 0; i < 64; i++) __asm volatile("nop");
        ss_flip();
        if (took >= lock) {             /* late: counts 4, an on-time one -1 */
            spare = 0;
            overruns += 4;
            if (overruns >= 8 && lock < 4) { lock++; overruns = 0; }
        } else {
            if (overruns > 0) overruns--;
            if (took <= lock - 2) {
                if (++spare >= 180 / lock && lock > 1) { lock--; spare = 0; }
            } else spare = 0;
        }
        if (nb != bri) {
            ss_wait_vblank();
            load_cram(nb);
            bri = nb;
        }
        DISPMODE = 1;
    }

    /* put the Green Hill background data back, once the slave is done
       and has dropped its cached copy of the scratch */
    DISPMODE = 0;
    V->quit = 1;
    V->frame = V->frame + 1;
    while (V->done != V->frame) ;
    V->quit = 0;
    {
        const uint8_t *src = ROM(prog_off + (uint32_t)(bg_map - (uint8_t *)0x06000000));
        uint32_t n = bg_map_end - bg_map;
        for (i = 0; i < (int)n; i += 4)
            *(uint32_t *)(bg_map + i) = *(const uint32_t *)(src + i);
    }
    COMM(8) = 4;
}
