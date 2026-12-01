"""Kiểm thử giao diện các tính năng mới: loại phòng, trẻ em/thú cưng, VietQR, thanh toán tại chỗ,
thông báo cho chủ nhà, xếp phòng, cấu hình nhận tiền. Chạy khi backend :8000 và frontend :5173 đang bật."""
import sys
from datetime import date, timedelta
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5173"
import os
OUT = os.environ.get("SHOT_DIR", "/home/claude/airbnb-clone/docs/screenshots")
errors = []


def shot(page, name, full=False):
    page.wait_for_timeout(700)
    if full:
        page.add_style_tag(content="header,.sticky{position:static!important}")
    page.screenshot(path=f"{OUT}/{name}.png", full_page=full)
    print("shot", name)


def login(page, email):
    page.goto(f"{BASE}/login")
    page.fill("input[type=email]", email)
    page.fill("input[type=password]", "123456")
    page.click("form button:has-text('Đăng nhập')")
    page.wait_for_url(lambda u: "/login" not in u, timeout=15000)


def logout(page):
    page.evaluate("localStorage.clear()")


def room_id(page, title):
    return page.evaluate("""async (t) => {
        const r = await fetch('/api/rooms/?page_size=50').then(r => r.json());
        return r.results.find(x => x.title === t).id }""", title)


def open_room(page, rid, start, nights, guests=1):
    """Mở trang căn hộ với ngày nhận/trả có sẵn trên URL (khung đặt phòng tự điền)."""
    ci = date.today() + timedelta(days=start)
    co = ci + timedelta(days=nights)
    page.goto(f"{BASE}/rooms/{rid}?check_in={ci}&check_out={co}&guests={guests}")
    page.wait_for_selector("text=Tổng cộng")
    page.wait_for_load_state("networkidle")


with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, locale="vi-VN", accept_downloads=True)
    page = ctx.new_page()
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.on("pageerror", lambda e: errors.append(str(e)))

    # ---- 1. Tìm kiếm với trẻ em + thú cưng ----
    page.goto(BASE)
    page.wait_for_load_state("networkidle")
    page.click("text=Thêm khách")
    page.click("button[aria-label='Tăng Trẻ em']")
    page.check("text=Thú cưng >> xpath=ancestor::label//input")
    shot(page, "40_tim_kiem_tre_em_thu_cung")
    page.click("button[aria-label='Tìm kiếm']")
    page.wait_for_timeout(1500)
    n = page.locator("text=chỗ ở phù hợp").inner_text()
    print("Kết quả có thú cưng + trẻ em:", n)

    # ---- 2. Khách đặt homestay Đà Lạt: chọn loại phòng, trẻ em, thú cưng, chuyển khoản VietQR ----
    login(page, "guest4@airbnb.local")
    rid = room_id(page, "Homestay đồi thông Đà Lạt")
    open_room(page, rid, 40, 2, 2)
    page.click("text=Phòng gia đình >> xpath=ancestor::button")
    page.locator(".sticky button", has_text="người lớn").click()
    page.click("button[aria-label='Tăng Trẻ em']")
    page.click("button[aria-label='Tăng Trẻ em']")
    page.check("text=Mang theo thú cưng >> xpath=ancestor::label//input")
    page.locator(".sticky p").first.click()      # đóng hộp chọn khách
    page.locator(".sticky label", has_text="Chuyển khoản ngân hàng").click()
    page.evaluate("window.scrollTo(0, 700)")
    shot(page, "41_chon_loai_phong_dat_phong")
    page.click("button:has-text('Đặt phòng & thanh toán')")
    page.wait_for_url("**/pay/bank/**", timeout=15000)
    page.wait_for_selector("img[alt='Mã VietQR']")
    shot(page, "42_chuyen_khoan_vietqr")
    with page.expect_download() as dl:
        page.click("text=Lưu mã QR về máy")
    dl.value.save_as(f"{OUT}/43_ma_vietqr_tai_ve.png")
    print("saved QR", dl.value.suggested_filename)
    page.click("button:has-text('Hoàn thành thanh toán')")
    page.wait_for_selector("text=Đặt phòng hoàn tất")
    shot(page, "44_dat_phong_hoan_tat")

    # ---- 3. Khách khác đặt “trả tại chỗ” ----
    logout(page)
    login(page, "guest5@airbnb.local")
    open_room(page, rid, 40, 2, 1)
    page.locator(".sticky label", has_text="Thanh toán khi đến nơi").click()
    page.locator('.sticky button.btn-primary').click()
    page.wait_for_url("**/my-bookings**", timeout=15000)
    shot(page, "45_chuyen_di_tra_tai_cho")

    # ---- 4. Chủ nhà (host4) nhận thông báo, xếp phòng ----
    logout(page)
    login(page, "host4@airbnb.local")
    page.goto(f"{BASE}/host")
    page.wait_for_load_state("networkidle")
    page.click("button[aria-label='Thông báo']")
    page.wait_for_timeout(800)
    shot(page, "46_thong_bao_chu_nha")
    page.keyboard.press("Escape")
    page.goto(f"{BASE}/host/bookings")
    page.wait_for_selector("text=Xếp phòng")
    shot(page, "47_don_can_xep_phong")
    page.locator("td button:has-text('Xếp phòng')").first.click()
    page.wait_for_selector("text=Chọn phòng còn trống")
    page.locator("div.grid.grid-cols-3 button").first.click()
    shot(page, "48_xep_phong")
    page.click("button:has-text('Xác nhận xếp phòng')")
    page.wait_for_timeout(1200)

    # ---- 5. Cấu hình nhận tiền & loại phòng ----
    page.goto(f"{BASE}/host/payout")
    page.wait_for_selector("img[alt='QR tài khoản']")
    shot(page, "49_nhan_thanh_toan")
    page.goto(f"{BASE}/host/rooms/{rid}/edit")
    page.wait_for_selector("text=Loại phòng & số phòng")
    page.locator("text=Loại phòng & số phòng").scroll_into_view_if_needed()
    page.evaluate("window.scrollBy(0, -260)")
    shot(page, "50_quan_ly_loai_phong")

    # ---- 6. Khách xem chuyến đi đã được xếp phòng ----
    logout(page)
    login(page, "guest4@airbnb.local")
    page.goto(f"{BASE}/my-bookings")
    page.wait_for_load_state("networkidle")
    shot(page, "51_chuyen_di_da_xep_phong")

    b.close()

print("ERRORS:", errors)
