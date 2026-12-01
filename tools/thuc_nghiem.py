"""
Thực nghiệm hiệu năng & tính đúng đắn khi truy cập đồng thời.
So sánh 2 cấu hình CSDL: SQL Server (cổng 8000) và SQLite (cổng 8001).
Chạy: python tools/thuc_nghiem.py   (backend phải đang chạy ở 2 cổng trên)
Kết quả: tools/ket_qua_thuc_nghiem.json
"""
import json
import os
import statistics
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta

TARGETS = {"SQL Server": "http://127.0.0.1:8000", "SQLite": "http://127.0.0.1:8001"}
N = 30
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ket_qua_thuc_nghiem.json")


def call(base, method, path, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            code, payload = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, payload = e.code, e.read()
    ms = (time.perf_counter() - t0) * 1000
    try:
        payload = json.loads(payload.decode("utf-8"))
    except Exception:
        payload = None
    return code, payload, ms


def login(base, email):
    code, p, _ = call(base, "POST", "/api/auth/login/", {"email": email, "password": "123456"})
    assert code == 200, (base, email, code, p)
    return p["access"]


def bench(base):
    host = login(base, "host1@airbnb.local")
    rooms = call(base, "GET", "/api/rooms/?page_size=50")[1]["results"]
    rid = rooms[0]["id"]
    ci = (date.today() + timedelta(days=60)).isoformat()
    co = (date.today() + timedelta(days=63)).isoformat()
    cases = [
        ("Danh sách phòng (trang 1)", "GET", "/api/rooms/", None, None),
        ("Tìm kiếm + lọc giá", "GET", "/api/rooms/?" + urllib.parse.urlencode(
            {"location": "Đà", "min_price": 500000, "max_price": 3000000}), None, None),
        ("Lọc phòng trống theo ngày", "GET", f"/api/rooms/?check_in={ci}&check_out={co}", None, None),
        ("Chi tiết phòng", "GET", f"/api/rooms/{rid}/", None, None),
        ("Báo giá + kiểm tra trống", "GET", f"/api/rooms/{rid}/quote/?check_in={ci}&check_out={co}", None, None),
        ("Đăng nhập (cấp JWT)", "POST", "/api/auth/login/", {"email": "guest1@airbnb.local", "password": "123456"}, None),
        ("Báo cáo doanh thu theo tháng", "GET", f"/api/reports/revenue/monthly/?year={date.today().year}", None, host),
        ("Báo cáo doanh thu theo phòng", "GET", f"/api/reports/revenue/by-room/?year={date.today().year}", None, host),
    ]
    res = []
    for name, m, path, body, tok in cases:
        call(base, m, path, body, tok)  # làm nóng
        times, codes = [], set()
        for _ in range(N):
            code, _, ms = call(base, m, path, body, tok)
            times.append(ms)
            codes.add(code)
        times.sort()
        res.append({"case": name, "avg_ms": round(statistics.mean(times), 1),
                    "p95_ms": round(times[int(len(times) * 0.95) - 1], 1),
                    "min_ms": round(times[0], 1), "codes": sorted(codes)})
    return res, rid


def concurrency(base, rid, threads=20, category_id=None):
    tokens = [login(base, f"guest{i}@airbnb.local") for i in range(1, 9)]
    offset = 200 + int(time.time()) % 100
    ci = (date.today() + timedelta(days=offset)).isoformat()
    co = (date.today() + timedelta(days=offset + 2)).isoformat()
    barrier = threading.Barrier(threads)
    results = []
    lock = threading.Lock()

    def worker(i):
        tok = tokens[i % len(tokens)]
        barrier.wait()
        code, p, ms = call(base, "POST", "/api/bookings/",
                           {"room_id": rid, "check_in": ci, "check_out": co, "num_guests": 1,
                            **({"category_id": category_id} if category_id else {})}, tok)
        with lock:
            results.append((code, p, ms, tok))

    ts = [threading.Thread(target=worker, args=(i,)) for i in range(threads)]
    t0 = time.perf_counter()
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    total = (time.perf_counter() - t0) * 1000
    created = [r for r in results if r[0] == 201]
    for code, p, _, tok in created:      # dọn dẹp: hủy đơn vừa tạo
        call(base, "POST", f"/api/bookings/{p['id']}/cancel/", {"reason": "Thực nghiệm"}, tok)
    summary = {}
    for code, *_ in results:
        summary[str(code)] = summary.get(str(code), 0) + 1
    return {"threads": threads, "dates": [ci, co], "status_counts": summary,
            "success": len(created), "total_ms": round(total, 1),
            "avg_ms": round(statistics.mean(r[2] for r in results), 1)}


def main():
    report = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "requests_per_case": N, "targets": {}}
    for name, base in TARGETS.items():
        try:
            call(base, "GET", "/api/amenities/")
        except Exception as e:
            print(f"[{name}] không kết nối được: {e}")
            continue
        print(f"== {name} ({base})")
        res, rid = bench(base)
        for r in res:
            print(f"  {r['case']:<32} avg {r['avg_ms']:>7} ms  p95 {r['p95_ms']:>7} ms  {r['codes']}")
        conc = concurrency(base, rid)
        print(f"  Đặt đồng thời {conc['threads']} luồng: {conc['status_counts']} (thành công {conc['success']})")
        # Loại phòng có nhiều phòng cụ thể: “Studio giường đôi” của Căn hộ dịch vụ Kim Mã (4 phòng)
        rooms = call(base, "GET", "/api/rooms/?page_size=50")[1]["results"]
        km = next((r for r in rooms if r["title"] == "Căn hộ dịch vụ Kim Mã"), None)
        conc_cat = None
        if km:
            cat = call(base, "GET", f"/api/rooms/{km['id']}/")[1]["categories"][0]
            conc_cat = concurrency(base, km["id"], category_id=cat["id"])
            conc_cat["category"] = f"{km['title']} – {cat['name']} ({cat['unit_count']} phòng)"
            print(f"  Đồng thời vào loại phòng {cat['unit_count']} phòng: {conc_cat['status_counts']}")
        report["targets"][name] = {"bench": res, "concurrency": conc, "concurrency_category": conc_cat}
    json.dump(report, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Đã lưu", OUT)


if __name__ == "__main__":
    main()
