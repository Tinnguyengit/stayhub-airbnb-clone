"""
python manage.py seed_data [--reset]
Tạo dữ liệu mẫu: tiện ích, người dùng (admin/chủ nhà/khách), phòng kèm ảnh,
đặt phòng, thanh toán và đánh giá trải đều các tháng → có số liệu báo cáo.
"""
import random
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import HostPayout, User
from apps.bookings.models import Booking
from apps.notifications.models import Notification
from apps.notifications.services import NotificationService
from apps.payments.models import Payment
from apps.reviews.models import Review
from apps.rooms.models import Amenity, BlockedDate, Room, RoomCategory, RoomImage, RoomUnit
from apps.rooms.services import PricingService

import json
import os

from django.conf import settings

from .imagegen import generate_room_images
from .seed_catalog import (AMENITIES, CATEGORIES, CITY_SLUGS, COMMENTS, GUESTS, HOST_PAYOUTS,
                           HOSTS, NO_CHILDREN, PAY_AT_PROPERTY, PETS_ALLOWED, ROOMS)

SEED_IMAGES = os.path.join(settings.BASE_DIR, "seed_images")


def _compress(path, max_side=1400, quality=82):
    """Thu nhỏ ảnh gốc (có thể vài MB) để trang web tải nhanh."""
    import io
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
    return buf.getvalue()


def seed_media(path):
    """
    Ảnh mẫu được nén một lần vào MEDIA_ROOT/seed/<nhóm>/<tệp> và dùng chung cho các phòng
    (tên tệp cố định → khi deploy có thể chuẩn bị sẵn lúc build bằng lệnh prepare_media).
    """
    rel = os.path.relpath(path, SEED_IMAGES).replace(os.sep, "/")
    name = f"seed/{rel}"
    dest = os.path.join(settings.MEDIA_ROOT, "seed", *rel.split("/"))
    if not os.path.exists(dest):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f:
            f.write(_compress(path))
    return name


class ImagePool:
    """Phân phối ảnh thật theo nhóm (bedroom, living, ...) xoay vòng để các phòng ít trùng ảnh."""

    def __init__(self):
        self.pools, self.pos = {}, {}
        if os.path.isdir(SEED_IMAGES):
            for g in os.listdir(SEED_IMAGES):
                d = os.path.join(SEED_IMAGES, g)
                if os.path.isdir(d) and not g.startswith("_"):
                    files = sorted(f for f in os.listdir(d) if f.lower().endswith(".jpg"))
                    if files:
                        self.pools[g] = [os.path.join(d, f) for f in files]
                        self.pos[g] = 0

    @property
    def available(self):
        return bool(self.pools)

    def take(self, group, used):
        pool = self.pools.get(group) or self.pools.get("bedroom") or next(iter(self.pools.values()))
        for _ in range(len(pool)):
            path = pool[self.pos.get(group, 0) % len(pool)]
            self.pos[group] = self.pos.get(group, 0) + 1
            if path not in used:
                return path
        return pool[0]

TZ = ZoneInfo("Asia/Ho_Chi_Minh")
PASSWORD = "123456"

class Command(BaseCommand):
    help = "Tạo dữ liệu mẫu cho hệ thống"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Xóa dữ liệu cũ trước")

    @transaction.atomic
    def handle(self, *args, **opts):
        rnd = random.Random(2026)
        if opts["reset"]:
            Notification.objects.all().delete()
            Review.objects.all().delete()
            Payment.objects.all().delete()
            Booking.objects.all().delete()
            RoomImage.objects.all().delete()
            Room.objects.all().delete()
            User.objects.exclude(is_superuser=True).delete()
            User.objects.filter(email="admin@airbnb.local").delete()

        amenities = [Amenity.objects.get_or_create(name=n, defaults={"icon": i})[0]
                     for n, i in AMENITIES]

        admin, created = User.objects.get_or_create(
            email="admin@airbnb.local",
            defaults={"full_name": "Quản trị viên", "role": User.Role.ADMIN,
                      "is_staff": True, "is_superuser": True})
        if created:
            admin.set_password(PASSWORD)
            admin.save()

        def mk(email, name, role, phone):
            u, c = User.objects.get_or_create(email=email, defaults={
                "full_name": name, "role": role, "phone": phone})
            if c:
                u.set_password(PASSWORD)
                u.date_joined = timezone.now() - timedelta(days=rnd.randint(380, 900))
                u.save()
            return u

        hosts = [mk(e, n, User.Role.HOST, ph) for e, n, ph in HOSTS]
        for h in hosts:
            if h.email in HOST_PAYOUTS:
                b, name, acc, holder = HOST_PAYOUTS[h.email]
                HostPayout.objects.update_or_create(user=h, defaults=dict(
                    bank_bin=b, bank_name=name, account_no=acc, account_name=holder))
        guests = [mk(e, n, User.Role.GUEST, ph) for e, n, ph in GUESTS]

        if Room.objects.exists():
            self.stdout.write(self.style.WARNING("Đã có phòng – bỏ qua (dùng --reset để tạo lại)."))
            return

        pool = ImagePool()
        by_name = {a.name: a for a in amenities}
        rooms = []
        for idx, r in enumerate(ROOMS):
            room = Room.objects.create(
                host=hosts[idx % len(hosts)], title=r["title"], city=r["city"], address=r["address"],
                description=r["desc"], room_type=r["type"], price_per_night=r["price"],
                cleaning_fee=r["cleaning"], max_guests=r["guests"], bedrooms=r["bedrooms"],
                beds=r["beds"], bathrooms=r["baths"],
                allow_pets=idx in PETS_ALLOWED, allow_children=idx not in NO_CHILDREN,
                accept_vnpay=False, accept_pay_at_property=idx in PAY_AT_PROPERTY,
                accept_bank_transfer=hosts[idx % len(hosts)].email in HOST_PAYOUTS,
                status=Room.Status.PENDING if idx == len(ROOMS) - 1 else Room.Status.APPROVED)
            names = list(r["amenities"])
            if idx in PETS_ALLOWED and "Cho phép thú cưng" not in names:
                names.append("Cho phép thú cưng")
            room.amenities.set([by_name[n] for n in names])
            for name, kind, price, cap, beds, area, codes in CATEGORIES[idx]:
                cat = RoomCategory.objects.create(room=room, name=name, kind=kind, price_per_night=price,
                                                  max_guests=cap, beds=beds, area=area)
                for code in codes:
                    RoomUnit.objects.create(category=cat, code=code,
                                            floor=code[1] if code[:1] in "PDL" and code[1:2].isdigit() else "")
            PricingService.sync_room_price(room)
            if pool.available:
                used = set()
                for order, group in enumerate(r["groups"]):
                    path = pool.take(group, used)
                    used.add(path)
                    RoomImage.objects.create(room=room, order=order, is_cover=(order == 0),
                                             image=seed_media(path))
            else:
                for order, (name, data) in enumerate(generate_room_images(idx, 5)):
                    img = RoomImage(room=room, order=order, is_cover=(order == 0))
                    img.image.save(name, ContentFile(data), save=False)
                    img.save()
            rooms.append(room)
        self._copy_city_images()
        BlockedDate.objects.create(room=rooms[0], start_date=date.today() + timedelta(days=20),
                                   end_date=date.today() + timedelta(days=22), reason="Bảo trì")

        # --- Đơn đã hoàn thành trong 10 tháng gần nhất (tạo doanh thu + đánh giá) ---
        today = date.today()
        approved = [r for r in rooms if r.is_public]
        n = 0
        for back in range(330, 3, -3):
            room = rnd.choice(approved)
            ci = today - timedelta(days=back)
            co = ci + timedelta(days=rnd.randint(1, 4))
            if co > today - timedelta(days=1):
                continue
            cat = rnd.choice(list(room.categories.all()))
            busy = Booking.objects.filter(category=cat, check_in__lt=co, check_out__gt=ci) \
                .values_list("unit_id", flat=True)
            unit = cat.units.exclude(id__in=list(busy)).first()
            if unit is None:
                continue
            guest = rnd.choice(guests)
            q = PricingService.quote(room, ci, co, cat)
            n_guests = rnd.randint(1, cat.max_guests)
            children = rnd.randint(0, n_guests - 1) if room.allow_children and n_guests > 2 else 0
            method = rnd.choice(room.payment_methods)
            b = Booking.objects.create(
                guest=guest, room=room, category=cat, unit=unit, check_in=ci, check_out=co,
                num_guests=n_guests, adults=n_guests - children, children=children,
                payment_method=method, nights=q.nights, price_per_night=q.price_per_night,
                cleaning_fee=q.cleaning_fee, service_fee=q.service_fee, total_price=q.total,
                status=Booking.Status.COMPLETED)
            Booking.objects.filter(pk=b.pk).update(
                created_at=datetime.combine(ci - timedelta(days=12), time(8), TZ))
            paid = datetime.combine(ci - timedelta(days=rnd.randint(2, 10)), time(10), TZ)
            Payment.objects.create(booking=b, user=guest, amount=q.total,
                                   method={"vnpay": Payment.Method.MOCK, "bank": Payment.Method.BANK,
                                           "cash": Payment.Method.CASH}[method],
                                   txn_ref=f"SEED{b.id:06d}",
                                   status=Payment.Status.SUCCESS, response_code="00",
                                   transaction_no=f"{14000000 + b.id}", bank_code="NCB",
                                   paid_at=paid)
            if rnd.random() < 0.75:
                rating = rnd.choices([5, 4, 3], [6, 3, 1])[0]
                rv = Review.objects.create(booking=b, room=room, guest=guest, rating=rating,
                                           comment=rnd.choice(COMMENTS[rating]))
                if rnd.random() < 0.5:
                    rv.host_reply = "Cảm ơn bạn đã lựa chọn chỗ ở của chúng tôi!"
                    rv.save()
                Review.objects.filter(pk=rv.pk).update(
                    created_at=datetime.combine(co + timedelta(days=1), time(9), TZ))
            n += 1

        # --- Một vài đơn sắp tới để demo: chờ xếp phòng, thanh toán tại chỗ, đã xếp phòng ---
        def future(room, guest, start, nights, method, cat_idx=0, adults=2, children=0, pets=False):
            ci = today + timedelta(days=start)
            co = ci + timedelta(days=nights)
            cat = list(room.categories.all())[cat_idx]
            q = PricingService.quote(room, ci, co, cat)
            b = Booking.objects.create(
                guest=guest, room=room, category=cat, check_in=ci, check_out=co,
                num_guests=adults + children, adults=adults, children=children, has_pets=pets,
                payment_method=method, nights=q.nights, price_per_night=q.price_per_night,
                cleaning_fee=q.cleaning_fee, service_fee=q.service_fee, total_price=q.total,
                status=Booking.Status.CONFIRMED, confirmed_at=timezone.now())
            NotificationService.booking_created(b)
            if method != "cash":
                Payment.objects.create(booking=b, user=guest, amount=b.total_price,
                                       method=Payment.Method.MOCK if method == "vnpay" else Payment.Method.BANK,
                                       txn_ref=f"SEED{b.id:06d}", status=Payment.Status.SUCCESS,
                                       response_code="00", paid_at=datetime.now(TZ), bank_code="NCB")
                b.mark_paid()
                NotificationService.payment_done(b, by_guest_claim=method == "bank")
            return b

        future(rooms[0], guests[0], 7, 2, "vnpay")                              # host1: chờ xếp phòng
        future(rooms[10], guests[1], 10, 3, "cash", cat_idx=1)                  # host1: trả tại chỗ
        b = future(rooms[2], guests[0], 14, 2, "bank", cat_idx=1, adults=2, children=1)   # host3
        b.unit, b.assigned_at = b.category.units.first(), timezone.now()
        b.save(update_fields=["unit", "assigned_at"])
        NotificationService.unit_assigned(b)
        future(rooms[4], guests[2], 30, 3, "vnpay", cat_idx=2, adults=2, children=2)     # host5
        future(rooms[8], guests[3], 5, 2, "cash", cat_idx=0, pets=True)                  # host4

        self.stdout.write(self.style.SUCCESS(
            f"Ảnh: {'thật (seed_images)' if pool.available else 'minh họa sinh tự động'}. "
            f"Đã tạo {len(rooms)} căn hộ, {RoomCategory.objects.count()} loại phòng, "
            f"{RoomUnit.objects.count()} phòng cụ thể, {n} đơn đã hoàn thành, {Review.objects.count()} đánh giá.\n"
            f"Tài khoản (mật khẩu {PASSWORD}): admin@airbnb.local, host1..5@airbnb.local, "
            f"guest1..8@airbnb.local"))

    def _copy_city_images(self):
        """Ảnh đại diện điểm đến -> MEDIA_ROOT/cities/<slug>.jpg (dùng cho trang chủ)."""
        dest = os.path.join(settings.MEDIA_ROOT, "cities")
        os.makedirs(dest, exist_ok=True)
        for slug in CITY_SLUGS.values():
            src_dir = os.path.join(SEED_IMAGES, f"city_{slug}")
            if os.path.isdir(src_dir):
                files = sorted(f for f in os.listdir(src_dir) if f.lower().endswith(".jpg"))
                if files:
                    with open(os.path.join(dest, f"{slug}.jpg"), "wb") as f:
                        f.write(_compress(os.path.join(src_dir, files[0]), 1000))
