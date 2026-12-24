"""Keep Hyperduel projectile workarounds out of games with shared model names."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
source = (root / "openbor-src/engine/openbor.c").read_text()
start = source.index("static int detect_hyperduel_projectile_compatibility(void)")
detect = source[start:source.index("void load_special_sprites()", start)]
start = source.index("    if(hyperduel_projectile_compatibility &&")
end = source.index("    if(projectile_entity->model &&", start + 5)
override = source[start:end]
harness = r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <strings.h>
#define stricmp strcasecmp
static const char *packfile;
static int content; /* 0 unrelated, 1 Hyperduel, 2 Airgallet, 3 mixed content. */
static int testpackfile(const char *path, const char *pak) {
    (void)pak;
    if(strstr(path, "kazama")) return content >= 2 ? 0 : -1;
    return content == 1 || content == 3 ? 0 : -1;
}
'''
harness += detect + r'''
static int hyperduel_projectile_compatibility;
static struct { int hRes; } videomodes = {320};
typedef struct { const char *name; } model;
typedef struct {
    int numframes;
    struct { int mode; struct { int min, max; } frame; } loop;
} animation;
typedef struct { model *model; animation *animation; struct { int offscreenkill; } modeldata; } entity;
static void apply_override(entity *projectile_entity) {
''' + override + r'''
}
int main(void) {
    packfile = "renamed-game.pak";
    content = 1;
    hyperduel_projectile_compatibility = detect_hyperduel_projectile_compatibility();
    assert(hyperduel_projectile_compatibility);
    model laser = {"las"};
    animation frames = {20, {0, {0, 0}}};
    entity projectile = {&laser, &frames, {200}};
    apply_override(&projectile);
    assert(projectile.modeldata.offscreenkill == 640);
    assert(frames.loop.mode == 1 && frames.loop.frame.min == 18 && frames.loop.frame.max == 19);
    projectile.modeldata.offscreenkill = 1000;
    apply_override(&projectile);
    assert(projectile.modeldata.offscreenkill == 1000);
    for(content = 0; content <= 3; ++content) {
        if(content == 1) continue;
        hyperduel_projectile_compatibility = detect_hyperduel_projectile_compatibility();
        assert(!hyperduel_projectile_compatibility);
        projectile.modeldata.offscreenkill = 200;
        frames.loop.mode = 0;
        frames.loop.frame.min = 3;
        frames.loop.frame.max = 15;
        apply_override(&projectile);
        assert(projectile.modeldata.offscreenkill == 200);
        assert(frames.loop.mode == 0 && frames.loop.frame.min == 3 && frames.loop.frame.max == 15);
    }
    puts("PASS: Hyperduel keeps its projectile fix; Airgallet and unrelated content retain PAK settings.");
}
'''
with tempfile.TemporaryDirectory(prefix="openbor-projectile-test-") as directory:
    binary = Path(directory) / "projectile-test"
    subprocess.run(["clang", "-x", "c", "-std=c99", "-fsanitize=undefined,bounds",
                    "-o", str(binary), "-"], input=harness, text=True, check=True)
    subprocess.run([str(binary)], check=True, timeout=10)
