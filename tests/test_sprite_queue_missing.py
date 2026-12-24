"""Compile the production sprite/GO paths and exercise missing optional assets."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
source = (root / "openbor-src/engine/source/gamelib/spriteq.c").read_text()
helper = source[source.index("void spriteq_add_sprite("):source.index("void spriteq_add_screen(")]
engine = (root / "openbor-src/engine/openbor.c").read_text()
start = engine.index("    if(global_config.showgo)", engine.index("void predrawstatus("))
go = engine[start:engine.index("    // Performance info.", start)]
harness = r'''
#include <assert.h>
#include <limits.h>
#include <stddef.h>
#include <stdio.h>
#define MAXQSPRITES 3
#define SQT_SPRITE 0
#define SCROLL_LEFT 1
#define SCROLL_RIGHT 2
typedef struct { int unused; } s_sprite;
typedef struct { int flag, flipx; void *table; } s_drawmethod;
typedef struct { s_sprite *sprite; char *filename; } node;
typedef struct { node *node; int centerx, centery; } s_sprite_map;
typedef struct {
    int type, x, y, z, sortid, params[3];
    s_sprite *frame;
    s_drawmethod drawmethod;
} qstruct;
static qstruct queue[MAXQSPRITES], *order[MAXQSPRITES];
static int spritequeue_len, load_calls, fail_load;
static s_sprite image;
s_sprite_map *sprite_map;
unsigned int sprites_loaded;
s_sprite *loadsprite2(char *filename, int *width, int *height) {
    (void)width; (void)height;
    assert(filename);
    ++load_calls;
    return fail_load ? NULL : &image;
}
'''
harness += helper + r'''
static struct { int showgo; } global_config;
static struct { int scrolldir; } level_storage, *level = &level_storage;
static struct { int vShift, hRes; } videomodes = {0, 320};
static int gosprite = -1, golsprite = -1;
static void draw_go(void) {
    s_drawmethod drawmethod = {0};
''' + go + r'''
}
int main(void) {
    node valid = {&image, "arrow"}, lazy = {NULL, "lazy"};
    s_sprite_map map[2] = {{&valid, 35, 23}, {&lazy, 7, 9}};
    sprite_map = map;
    sprites_loaded = 2;
    spriteq_add_sprite(280, 60, 10000, -1, NULL, 0);
    spriteq_add_sprite(0, 0, 0, INT_MIN, NULL, 0);
    spriteq_add_sprite(0, 0, 0, 2, NULL, 0);
    spriteq_add_sprite(0, 0, 0, INT_MAX, NULL, 0);
    assert(spritequeue_len == 0 && load_calls == 0);
    sprite_map = NULL;
    spriteq_add_sprite(0, 0, 0, 0, NULL, 0);
    sprite_map = map;
    map[0].node = NULL;
    spriteq_add_sprite(0, 0, 0, 0, NULL, 0);
    map[0].node = &valid;
    lazy.filename = NULL;
    spriteq_add_sprite(0, 0, 0, 1, NULL, 0);
    lazy.filename = "lazy";
    fail_load = 1;
    spriteq_add_sprite(0, 0, 0, 1, NULL, 0);
    assert(spritequeue_len == 0 && load_calls == 1);
    fail_load = 0;
    s_drawmethod method = {1, 1, &image};
    spriteq_add_sprite(4, 5, 6, 1, &method, 7);
    assert(spritequeue_len == 1 && load_calls == 2);
    assert(queue[0].frame == &image && queue[0].x == 4 && queue[0].sortid == 7);
    assert(queue[0].drawmethod.flipx == 1 && queue[0].params[1] == 7);
    assert(queue[0].params[2] == 9 && order[0] == &queue[0]);
    spritequeue_len = MAXQSPRITES;
    lazy.sprite = NULL;
    spriteq_add_sprite(0, 0, 0, 1, NULL, 0);
    assert(load_calls == 2);

    spritequeue_len = 0;
    global_config.showgo = 1;
    level->scrolldir = SCROLL_RIGHT;
    draw_go(); /* Crash report: rightward GO with gosprite == -1. */
    level->scrolldir = SCROLL_LEFT;
    draw_go();
    assert(spritequeue_len == 0);
    golsprite = 0;
    draw_go(); /* Left-only assets remain usable without a right arrow. */
    assert(spritequeue_len == 1 && queue[0].x == 40);
    spritequeue_len = 0;
    golsprite = -1;
    gosprite = 0;
    draw_go();
    assert(spritequeue_len == 1 && queue[0].drawmethod.flipx == 1);
    spritequeue_len = 0;
    level->scrolldir = SCROLL_RIGHT;
    draw_go();
    assert(spritequeue_len == 1 && queue[0].x == 280);
    puts("PASS: missing/invalid sprites are skipped; lazy loads and GO arrows remain correct.");
}
'''
with tempfile.TemporaryDirectory(prefix="openbor-sprite-test-") as directory:
    binary = Path(directory) / "sprite-test"
    subprocess.run(["clang", "-x", "c", "-std=c99", "-fsanitize=undefined,bounds",
                    "-o", str(binary), "-"], input=harness, text=True, check=True)
    subprocess.run([str(binary)], check=True, timeout=10)
