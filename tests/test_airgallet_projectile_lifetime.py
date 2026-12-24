"""Exercise the production terminal-frame guard without looping attack frames."""
from pathlib import Path
import subprocess
import tempfile

source = (Path(__file__).resolve().parents[1] / "openbor-src/engine/openbor.c").read_text()
start = source.index("static int retain_airgallet_projectile_frame(")
helper = source[start:source.index("int check_lost()", start)]
start = source.index("        if(retain_airgallet_projectile_frame(self, f))")
guard = source[start:source.index("        //Specified loop break frame.", start)]
harness = r'''
#include <assert.h>
#include <strings.h>
#include <stdio.h>
#define stricmp strcasecmp
#define TYPE_SHOT 1
#define TYPE_PLAYER 2
#define ANI_IDLE 0
#define ANIMATING_NONE 0
static int airgallet_projectile_compatibility = 1;
typedef struct { const char *name; } model;
typedef struct { int numframes; struct { int mode; } loop; } animation;
typedef struct entity {
    model *model;
    animation *animation;
    struct entity *owner;
    struct { int type; } modeldata;
    struct { float x; } velocity;
    int animating, animpos, attack_id_outgoing, autokill, animnum;
} entity;
''' + helper + r'''
static int advance(entity *self) {
    int f = self->animpos + self->animating;
''' + guard + r'''
    return f;
}
int main(void) {
    model laser = {"las"};
    animation frames = {21, {0}};
    entity player = {.modeldata = {TYPE_PLAYER}};
    entity shot = {.model = &laser, .animation = &frames, .owner = &player,
                   .modeldata = {TYPE_SHOT}, .velocity = {3}, .animating = 1,
                   .animpos = 19, .attack_id_outgoing = 123, .autokill = 7};
    assert(advance(&shot) == 19);
    assert(shot.animating == ANIMATING_NONE);
    assert(shot.velocity.x == 3 && shot.attack_id_outgoing == 123 && shot.autokill == 7);
    assert(frames.loop.mode == 0);
    shot.animating = 1;
    assert(!retain_airgallet_projectile_frame(&shot, 18));
    airgallet_projectile_compatibility = 0;
    assert(advance(&shot) == 20 && shot.animating == 1);
    airgallet_projectile_compatibility = 1;
    laser.name = "explosion";
    assert(advance(&shot) == 20);
    laser.name = "shta";
    assert(retain_airgallet_projectile_frame(&shot, 20));
    shot.animnum = 1;
    assert(!retain_airgallet_projectile_frame(&shot, 20));
    shot.animnum = ANI_IDLE;
    shot.owner = NULL;
    assert(!retain_airgallet_projectile_frame(&shot, 20));
    shot.owner = &player;
    shot.velocity.x = 0;
    assert(!retain_airgallet_projectile_frame(&shot, 20));
    shot.velocity.x = -3;
    frames.loop.mode = 1;
    assert(!retain_airgallet_projectile_frame(&shot, 20));
    frames.loop.mode = 0;
    assert(retain_airgallet_projectile_frame(&shot, 20));
    puts("PASS: Airgallet retains moving shot frames without replaying attacks; other content is unchanged.");
}
'''
with tempfile.TemporaryDirectory(prefix="openbor-shot-lifetime-") as directory:
    binary = Path(directory) / "test"
    subprocess.run(["clang", "-x", "c", "-std=c99", "-fsanitize=undefined,bounds",
                    "-o", str(binary), "-"], input=harness, text=True, check=True)
    subprocess.run([str(binary)], check=True, timeout=10)
