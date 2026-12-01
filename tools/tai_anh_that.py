"""
Tải ảnh THẬT (giấy phép miễn phí) cho dữ liệu mẫu.

Nguồn 1: Unsplash (Unsplash License – dùng miễn phí, kể cả thương mại; bỏ qua ảnh Unsplash+).
Nguồn 2 (dự phòng): Wikimedia Commons (giấy phép CC – ghi nguồn tác giả).

Kết quả: backend/seed_images/<nhóm>/*.jpg và backend/seed_images/credits.json
Chạy: python tools/tai_anh_that.py
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "backend", "seed_images")
# Theo chính sách của Wikimedia/Openverse: User-Agent mô tả rõ ứng dụng + liên hệ
UA = {"User-Agent": "StayHubStudentProject/1.0 (Binh Duong University coursework; contact: stayhub-demo@example.edu) python-urllib"}

GROUPS = {
    "bedroom":  (["hotel bedroom", "apartment bedroom", "cozy bedroom interior",
                  "hotel room interior", "resort room interior", "guest room bed"], 22),
    "living":   (["apartment living room", "modern living room interior",
                  "living room interior design", "hotel suite living room"], 14),
    "bathroom": (["hotel bathroom", "modern bathroom interior", "hotel bathroom interior"], 10),
    "kitchen":  (["apartment kitchen interior", "modern kitchen interior", "open kitchen apartment"], 8),
    "pool":     (["villa swimming pool", "resort pool", "infinity pool", "hotel swimming pool",
                  "private pool villa"], 10),
    "beach":    (["beach bungalow", "beach resort room", "beach resort Vietnam",
                  "bungalow resort beach", "Mui Ne resort"], 8),
    "cabin":    (["wooden cabin interior", "pine forest cabin"], 8),
    "exterior": (["villa exterior", "modern house exterior", "modern villa", "villa Bali"], 8),
    "city_ha-noi":       (["Hanoi Vietnam"], 2),
    "city_ho-chi-minh":  (["Ho Chi Minh City skyline"], 2),
    "city_da-nang":      (["Da Nang Vietnam"], 2),
    "city_da-lat":       (["Da Lat Vietnam"], 2),
    "city_nha-trang":    (["Nha Trang beach"], 2),
    "city_hoi-an":       (["Hoi An ancient town"], 2),
    "city_phu-quoc":     (["Phu Quoc island"], 2),
    "city_sa-pa":        (["Sapa rice terraces"], 2),
}


def get_json(url):
    req = urllib.request.Request(url, headers={**UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def download(url, path):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
        f.write(r.read())


def unsplash(query, per_page=30):
    url = "https://unsplash.com/napi/search/photos?" + urllib.parse.urlencode(
        {"query": query, "per_page": per_page, "orientation": "landscape"})
    data = get_json(url)
    for p in data.get("results", []):
        if p.get("premium") or p.get("plus"):
            continue
        yield {
            "id": "us_" + p["id"],
            "url": p["urls"]["raw"] + "&w=1400&h=930&fit=crop&q=80&fm=jpg",
            "author": p["user"]["name"],
            "source": p["links"]["html"],
            "license": "Unsplash License",
            "alt": p.get("alt_description") or query,
        }


def openverse(query, per_page=30):
    """Openverse (WordPress Foundation) – kho ảnh giấy phép mở, không cần API key."""
    url = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({
        "q": query, "page_size": per_page, "license_type": "commercial",
        "aspect_ratio": "wide", "size": "large", "mature": "false"})
    data = get_json(url)
    for p in data.get("results", []):
        if (p.get("width") or 0) < 900:
            continue
        yield {
            "id": "ov_" + p["id"].replace("-", "")[:16],
            "url": p["url"],
            "author": (p.get("creator") or "Openverse")[:80],
            "source": p.get("foreign_landing_url") or p.get("url"),
            "license": f"CC {p.get('license', '').upper()} {p.get('license_version') or ''}".strip(),
            "alt": p.get("title") or query,
        }


def wikimedia(query, limit=30):
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
        "gsrsearch": f"{query} filetype:bitmap", "gsrlimit": limit, "prop": "imageinfo",
        "iiprop": "url|extmetadata|size", "iiurlwidth": 1400})
    data = get_json(url)
    for page in (data.get("query", {}).get("pages", {}) or {}).values():
        info = (page.get("imageinfo") or [{}])[0]
        if info.get("width", 0) < 1000 or info.get("width", 0) < info.get("height", 1):
            continue
        meta = info.get("extmetadata", {})
        author = meta.get("Artist", {}).get("value", "Wikimedia Commons")
        import re
        author = re.sub("<[^>]+>", "", author).strip()[:80]
        yield {
            "id": "wm_" + str(page["pageid"]),
            "url": info.get("thumburl") or info["url"],
            "author": author,
            "source": info.get("descriptionurl"),
            "license": meta.get("LicenseShortName", {}).get("value", "CC"),
            "alt": page.get("title", query),
        }


def main():
    os.makedirs(OUT, exist_ok=True)
    credits_path = os.path.join(OUT, "credits.json")
    credits = json.load(open(credits_path, encoding="utf-8")) if os.path.exists(credits_path) else {}
    # Ảnh đã bị loại khi duyệt thủ công nằm trong seed_images/_loai -> không tải lại
    rejected = set()
    for dp, _, files in os.walk(os.path.join(OUT, "_loai")):
        rejected |= {f[:-4] for f in files if f.endswith(".jpg")}
    for group, (queries, need) in GROUPS.items():
        folder = os.path.join(OUT, group)
        os.makedirs(folder, exist_ok=True)
        have = [f for f in os.listdir(folder) if f.endswith(".jpg")]
        if len(have) >= need:
            print(f"[{group}] đã có {len(have)} ảnh – bỏ qua")
            continue
        seen = {f[:-4] for f in have}
        skip = seen | rejected
        for q in queries:
            for provider in (openverse, wikimedia, unsplash):
                if len(seen) >= need:
                    break
                time.sleep(1.2)
                try:
                    items = list(provider(q))
                except Exception as e:  # mạng / chặn
                    print(f"  ! {provider.__name__}('{q}') lỗi: {e}")
                    continue
                for it in items:
                    if len(seen) >= need:
                        break
                    if it["id"] in skip:
                        continue
                    skip.add(it["id"])
                    path = os.path.join(folder, it["id"] + ".jpg")
                    try:
                        download(it["url"], path)
                    except Exception as e:
                        print(f"  ! tải {it['id']} lỗi: {e}")
                        continue
                    seen.add(it["id"])
                    credits[f"{group}/{it['id']}.jpg"] = {k: it[k] for k in ("author", "source", "license", "alt")}
                    time.sleep(0.6)
            if len(seen) >= need:
                break
        print(f"[{group}] {len(seen)}/{need} ảnh")
        json.dump(credits, open(credits_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    total = sum(len([f for f in os.listdir(os.path.join(OUT, g)) if f.endswith('.jpg')]) for g in GROUPS)
    print(f"XONG: {total} ảnh trong {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
