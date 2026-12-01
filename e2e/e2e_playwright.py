import re, sys, json, time
from datetime import date, timedelta
from playwright.sync_api import sync_playwright, expect

BASE = "http://127.0.0.1:5173"
OUT = "/home/claude/airbnb-clone/docs/screenshots"
errors = []

def shot(page, name, full=False):
    page.wait_for_timeout(600)
    if full:  # tránh thanh điều hướng "dính" bị lặp giữa ảnh chụp toàn trang
        page.add_style_tag(content="header,.sticky{position:static!important}")
    page.screenshot(path=f"{OUT}/{name}.png", full_page=full)
    print("shot", name)

def login(page, email):
    page.goto(f"{BASE}/login")
    page.fill("input[type=email]", email)
    page.fill("input[type=password]", "123456")
    page.click("form button:has-text('Đăng nhập')")
    page.wait_for_url(lambda u: "/login" not in u, timeout=10000)

def logout(ctx):
    ctx.clear_cookies()
    for p in ctx.pages:
        p.evaluate("localStorage.clear()")

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, locale="vi-VN")
    page = ctx.new_page()
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.on("pageerror", lambda e: errors.append(str(e)))

    # 1. Trang chủ
    page.goto(BASE); page.wait_for_selector("text=chỗ ở phù hợp")
    page.wait_for_load_state("networkidle")
    shot(page, "01_trang_chu")
    # 2. Tìm kiếm + lọc
    page.fill("input[placeholder='Bạn muốn đi đâu?']", "Đà")
    page.click("button:has-text('Tìm kiếm')")
    page.wait_for_url(re.compile("location="))
    page.wait_for_load_state("networkidle")
    page.click("button:has-text('Bộ lọc')")
    page.wait_for_selector("text=Khoảng giá mỗi đêm")
    shot(page, "02_bo_loc")
    page.click("button:has-text('Hiển thị kết quả')")
    shot(page, "03_ket_qua_tim_kiem")

    # 3. Chi tiết phòng (phòng của host1)
    page.goto(BASE + "/?location=Hồ Tây"); page.wait_for_load_state("networkidle")
    page.click("a.group.block[href^='/rooms/']")
    page.wait_for_selector("text=Giới thiệu chỗ ở"); page.wait_for_load_state("networkidle")
    room_url = page.url
    room_id = int(room_url.rstrip("/").split("/")[-1].split("?")[0])
    shot(page, "04_chi_tiet_phong", full=True)

    # 4. Khách đăng nhập và đặt phòng
    login(page, "guest1@airbnb.local")
    ci = date.today() + timedelta(days=40); co = ci + timedelta(days=3)
    page.goto(f"{BASE}/rooms/{room_id}?check_in={ci}&check_out={co}&guests=2")
    page.wait_for_selector("text=Tổng cộng")
    page.locator('.sticky button', has_text='Nhận phòng').click()   # mở lịch
    page.wait_for_selector(".rdp-root")
    shot(page, "05_dat_phong_chon_ngay")
    page.locator('.sticky button', has_text='Nhận phòng').click()
    page.click("button:has-text('Đặt phòng')")
    page.wait_for_url(re.compile("/my-bookings"))
    page.wait_for_selector("text=Chờ xác nhận")
    shot(page, "06_chuyen_di_cho_xac_nhan")
    booking_id = int(re.search(r"highlight=(\d+)", page.url).group(1))
    logout(ctx)

    # 5. Chủ nhà xác nhận
    login(page, "host1@airbnb.local")
    page.wait_for_selector("text=Doanh thu năm"); page.wait_for_load_state("networkidle")
    shot(page, "07_host_dashboard")
    page.goto(BASE + "/host/bookings"); page.wait_for_selector(f"text=#{booking_id}")
    shot(page, "08_host_don_dat_phong")
    row = page.locator("tr", has_text=f"#{booking_id}")
    row.locator("button:has-text('Xác nhận')").click()
    page.wait_for_selector("text=Đã xác nhận đơn")
    logout(ctx)

    # 6. Khách thanh toán (cổng mô phỏng VNPay)
    login(page, "guest1@airbnb.local")
    page.goto(BASE + "/my-bookings")
    card = page.locator(".card", has_text=f"#{booking_id}")
    card.locator("button:has-text('Thanh toán')").click()
    page.wait_for_selector("text=Tiếp tục thanh toán")
    shot(page, "09_thanh_toan_vnpay")
    page.click("button:has-text('Tiếp tục thanh toán')")
    page.wait_for_url(re.compile("vnpay-return"))
    page.wait_for_selector("text=Thanh toán thành công")
    shot(page, "10_thanh_toan_thanh_cong")
    page.goto(BASE + "/my-bookings"); page.wait_for_selector("text=Đã thanh toán")
    shot(page, "11_chuyen_di_cua_toi")
    # Tab đã ở -> đánh giá
    page.click("button:has-text('Đã ở')"); page.wait_for_timeout(800)
    if page.locator("button:has-text('Đánh giá')").count():
        page.locator("button:has-text('Đánh giá')").first.click()
        page.fill("textarea[placeholder^='Chia sẻ']", "Căn hộ rất đẹp, chủ nhà nhiệt tình. Rất đáng tiền!")
        shot(page, "12_danh_gia")
        page.click("button:has-text('Gửi đánh giá')")
        page.wait_for_selector("text=Cảm ơn bạn đã đánh giá")
    logout(ctx)

    # 7. Chủ nhà: phòng, thêm phòng mới, báo cáo, đánh giá
    login(page, "host1@airbnb.local")
    page.goto(BASE + "/host/rooms"); page.wait_for_selector("text=Phòng của tôi"); page.wait_for_load_state("networkidle")
    shot(page, "13_host_phong_cua_toi")
    page.goto(BASE + "/host/rooms/new"); page.wait_for_selector("text=Đăng phòng mới")
    page.fill("input[placeholder^='VD:']", "Căn hộ Mường Thanh view biển")
    page.fill("textarea", "Căn hộ 2 phòng ngủ, ban công nhìn ra biển Mỹ Khê, đầy đủ nội thất.")
    labels = page.locator("label.label")
    page.locator("div:has(> label:text-is('Thành phố *')) input").fill("Đà Nẵng")
    page.locator("div:has(> label:text-is('Địa chỉ *')) input").fill("270 Võ Nguyên Giáp, Sơn Trà")
    page.locator("div:has(> label:text-is('Giá / đêm (VND) *')) input").fill("1350000")
    for n in ["Wifi", "Điều hòa", "Bếp", "Hồ bơi", "Ban công"]:
        page.locator(f"button:has-text('{n}')").first.click()
    page.set_input_files("input[type=file]", [f"/home/claude/airbnb-clone/backend/media/rooms/{p}" for p in []] or __import__("glob").glob("/home/claude/airbnb-clone/backend/media/rooms/*/*/room4_*.jpg")[:4])
    page.wait_for_timeout(500)
    shot(page, "14_host_dang_phong_moi", full=True)
    page.click("button:has-text('Đăng phòng')")
    page.wait_for_url(re.compile("/host/rooms$")); page.wait_for_selector("text=Chờ duyệt")
    page.goto(BASE + "/host/revenue"); page.wait_for_selector("text=Doanh thu theo phòng"); page.wait_for_load_state("networkidle")
    shot(page, "15_bao_cao_doanh_thu", full=True)
    page.goto(BASE + "/host/reviews"); page.wait_for_selector("text=Đánh giá từ khách")
    shot(page, "16_host_danh_gia")
    page.goto(BASE + f"/host/rooms/{room_id}/edit"); page.wait_for_selector("text=Lịch phòng"); page.wait_for_load_state("networkidle")
    shot(page, "17_host_sua_phong", full=True)
    logout(ctx)

    # 8. Admin
    login(page, "admin@airbnb.local")
    page.wait_for_selector("text=Tổng quan hệ thống"); page.wait_for_load_state("networkidle")
    shot(page, "18_admin_tong_quan")
    page.goto(BASE + "/admin/rooms"); page.wait_for_selector("text=Mường Thanh"); page.wait_for_load_state("networkidle")
    shot(page, "19_admin_kiem_duyet")
    page.locator(".card", has_text="Mường Thanh").locator("button:has-text('Xem chi tiết')").click()
    page.wait_for_selector("text=Chủ nhà:")
    shot(page, "20_admin_duyet_chi_tiet")
    page.locator("button:has-text('Duyệt')").last.click()
    page.wait_for_selector("text=Đã duyệt phòng")
    page.goto(BASE + "/admin/users"); page.wait_for_selector("text=Quản lý người dùng"); page.wait_for_load_state("networkidle")
    shot(page, "21_admin_nguoi_dung")
    logout(ctx)

    # 9. Đăng ký + trang đăng nhập
    page.goto(BASE + "/register"); page.wait_for_selector("text=Tạo tài khoản")
    shot(page, "22_dang_ky")
    page.goto(BASE + "/login"); shot(page, "23_dang_nhap")

    # 10. Phòng mới duyệt đã hiện công khai
    page.goto(BASE + "/?location=Mường Thanh"); page.wait_for_selector("text=Mường Thanh")
    # Mobile
    m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    mp = m.new_page(); mp.goto(BASE); mp.wait_for_load_state("networkidle"); mp.wait_for_timeout(800)
    mp.screenshot(path=f"{OUT}/24_mobile_trang_chu.png")
    b.close()

print("ERRORS:", json.dumps(errors, ensure_ascii=False, indent=1))
