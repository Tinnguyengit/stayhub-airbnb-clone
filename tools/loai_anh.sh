#!/bin/sh
# Di chuyển các ảnh bị loại (danh sách tools/anh_bi_loai.txt) vào seed_images/_loai
cd "$(dirname "$0")/../backend/seed_images" || exit 1
while read -r f; do
  [ -z "$f" ] && continue
  [ -f "$f" ] || continue
  mkdir -p "_loai/$(dirname "$f")" && mv -n "$f" "_loai/$f"
done < ../../tools/anh_bi_loai.txt
