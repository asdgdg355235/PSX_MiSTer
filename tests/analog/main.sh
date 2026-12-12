set -eu
here=$(realpath "$(dirname "$0")")
cd "$MAIN"
test "$(git rev-parse HEAD)" = 11eb99665f0393b57f6a8885d8ce713d899d0b9d
cc -c lib/md5/md5.c -o "$OUT/md5.o"
# Unreachable Linux menu background rendering must never run in this console test.
for fn in blend_image_onto_image context_set_image create_image create_image_using_data free_image image_get_data image_get_height image_get_width image_orientate image_set_has_alpha load_image_with_error_return;do
    echo "void imlib_$fn(void){__builtin_trap();}"
done | cc -x c -c - -o "$OUT/menu.o"
c++ -std=gnu++17 -O1 -I. -Ilib/libchdr/include -ffunction-sections -fdata-sections "$here/main_video.cpp" str_util.cpp "$OUT/md5.o" "$OUT/menu.o" -Wl,--gc-sections -o "$OUT/video"
: > "$OUT/requests"
cd "$OUT"
# app_restart uses exec, so cached capabilities must start fresh on every switch.
for scenario in 4 0 1 2 3 4;do
    timeout 20 ./video "$scenario" requests
done
