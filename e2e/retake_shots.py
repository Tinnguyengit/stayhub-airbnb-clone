"""Chụp lại các màn hình thay đổi sau khi bổ sung loại phòng / thanh toán / thông báo."""
import glob, re
from datetime import date, timedelta
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:5173"
OUT = "/home/claude/airbnb-clone/docs/screenshots"

def shot(page, name, full=False):
    page.wait_for_timeout(700)
    if full:
        page.add_style_tag(content="header,.sticky{position:static!important}")
    page.screenshot(path=f"{OUT}/{name}.png", full_page=full); print("shot", name)

def login(page, email):
    page.goto(BASE + "/login"); page.fill("input[type=email]", email); page.fill("input[type=password]", "123456")
    page.click("form button:has-text('Đăng nhập')"); page.wait_for_url(lambda u: "/login" not in u)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 900}, locale="vi-VN")
    page.goto(BASE); page.wait_for_load_state("networkidle")
    shot(page, "01_trang_chu")
    page.goto(BASE + "/?location=Đà"); page.wait_for_load_state("networkidle")
    page.click("button:has-text('Bộ lọc')"); page.wait_for_selector("text=Khách đi cùng")
    shot(page, "02_bo_loc")
    rid = page.evaluate("fetch('/api/rooms/?page_size=50').then(r=>r.json()).then(d=>d.results.find(x=>x.title==='Căn hộ dịch vụ Kim Mã').id)")
    page.goto(f"{BASE}/rooms/{rid}"); page.wait_for_selector("text=Chọn loại phòng"); page.wait_for_load_state("networkidle")
    shot(page, "04_chi_tiet_phong", full=True)
    ci = date.today() + timedelta(days=50)
    page.goto(f"{BASE}/rooms/{rid}?check_in={ci}&check_out={ci + timedelta(days=3)}&guests=2")
    page.wait_for_selector("text=Tổng cộng"); page.wait_for_load_state("networkidle")
    page.locator('.sticky button', has_text='Nhận phòng').click(); page.wait_for_selector(".rdp-root")
    page.evaluate("window.scrollTo(0, 650)")
    shot(page, "05_dat_phong_chon_ngay")
    login(page, "host1@airbnb.local")
    page.goto(BASE + "/host"); page.wait_for_selector("text=Doanh thu năm"); page.wait_for_load_state("networkidle")
    shot(page, "07_host_dashboard")
    page.goto(BASE + "/host/rooms/new"); page.wait_for_selector("text=Đăng phòng mới")
    page.fill("input[placeholder^='VD:']", "Căn hộ Mường Thanh view biển")
    page.fill("textarea", "Căn hộ 2 phòng ngủ, ban công nhìn ra biển Mỹ Khê, đầy đủ nội thất.")
    page.locator("div:has(> label:text-is('Thành phố *')) input").fill("Đà Nẵng")
    page.locator("div:has(> label:text-is('Địa chỉ *')) input").fill("270 Võ Nguyên Giáp, Sơn Trà")
    page.locator("div:has(> label:text-is('Giá / đêm (VND) *')) input").fill("1350000")
    for n in ["Wifi", "Điều hòa", "Bếp", "Hồ bơi", "Ban công"]:
        page.locator(f"button:has-text('{n}')").first.click()
    page.locator("label", has_text="Thanh toán khi đến nơi").locator("input").check()
    page.set_input_files("input[type=file]", sorted(glob.glob("/home/claude/airbnb-clone/backend/media/seed/living/*.jpg"))[:2] + sorted(glob.glob("/home/claude/airbnb-clone/backend/media/seed/bedroom/*.jpg"))[:2])
    shot(page, "14_host_dang_phong_moi", full=True)
    page.goto(BASE + "/host/rooms"); page.wait_for_load_state("networkidle")
    shot(page, "13_host_phong_cua_toi")
    rid2 = page.evaluate("fetch('/api/rooms/?page_size=50').then(r=>r.json()).then(d=>d.results.find(x=>x.title==='Phòng riêng ấm áp gần chợ đêm').id)")
    page.goto(f"{BASE}/host/rooms/{rid2}/edit"); page.wait_for_selector("text=Loại phòng & số phòng"); page.wait_for_load_state("networkidle")
    shot(page, "17_host_sua_phong", full=True)
    m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    mp = m.new_page(); mp.goto(BASE); mp.wait_for_load_state("networkidle"); mp.wait_for_timeout(800)
    mp.screenshot(path=f"{OUT}/24_mobile_trang_chu.png")
    b.close()
