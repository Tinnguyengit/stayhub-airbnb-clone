from django.db import transaction
from django.utils import timezone

from apps.common.exceptions import DomainError
from apps.notifications.services import NotificationService
from apps.rooms.models import Room, RoomCategory
from apps.rooms.services import AvailabilityService, PricingService

from .models import Booking


class BookingService:
    """
    Nghiệp vụ đặt phòng – không cần chủ nhà duyệt: còn phòng trống là giữ chỗ ngay.
    Bảo đảm không vượt số phòng của loại phòng kể cả khi nhiều người đặt cùng lúc.
    """

    @staticmethod
    def _resolve_category(room, category_id):
        cats = room.categories.filter(is_active=True)
        if category_id:
            cat = cats.filter(pk=category_id).first()
            if not cat:
                raise DomainError("Loại phòng không tồn tại.", "category_not_found", 404)
            return cat.pk
        if cats.count() == 1:
            return cats.first().pk
        raise DomainError("Vui lòng chọn loại phòng.", "category_required")

    @classmethod
    @transaction.atomic
    def create_booking(cls, guest, room_id, check_in, check_out, num_guests=None, note="",
                       category_id=None, adults=None, children=0, has_pets=False,
                       payment_method=None):
        room = Room.objects.select_related("host").filter(pk=room_id).first()
        if room is None or not room.is_public:
            raise DomainError("Phòng không tồn tại hoặc chưa được duyệt.", "room_not_found", 404)
        if room.host_id == guest.id:
            raise DomainError("Bạn không thể đặt phòng của chính mình.")

        # Khóa dòng LOẠI PHÒNG (SELECT ... FOR UPDATE / UPDLOCK trên SQL Server): các yêu cầu
        # đặt cùng loại phòng phải xếp hàng → đếm số phòng còn trống luôn chính xác.
        category = RoomCategory.objects.select_for_update().get(pk=cls._resolve_category(room, category_id))

        adults = adults if adults is not None else (num_guests or 1)
        if adults < 1:
            raise DomainError("Cần ít nhất 1 người lớn.")
        total_guests = adults + (children or 0)
        if total_guests > category.max_guests:
            raise DomainError(f"Loại phòng “{category.name}” chỉ cho tối đa {category.max_guests} khách.")
        if children and not room.allow_children:
            raise DomainError("Chỗ nghỉ này không nhận trẻ em dưới 17 tuổi.", "children_not_allowed")
        if has_pets and not room.allow_pets:
            raise DomainError("Chỗ nghỉ này không cho mang thú cưng.", "pets_not_allowed")

        methods = room.payment_methods
        payment_method = payment_method or (methods[0] if methods else None)
        if payment_method not in methods:
            raise DomainError("Chủ nhà không nhận phương thức thanh toán này.", "method_not_allowed")

        AvailabilityService.validate_dates(check_in, check_out)
        Booking.expire_unpaid()
        if not AvailabilityService.category_available(category, check_in, check_out):
            raise DomainError(f"“{category.name}” đã hết phòng trong khoảng ngày này.",
                              "not_available", 409)

        q = PricingService.quote(room, check_in, check_out, category)
        booking = Booking.objects.create(
            guest=guest, room=room, category=category, check_in=check_in, check_out=check_out,
            adults=adults, children=children or 0, has_pets=has_pets, num_guests=total_guests,
            payment_method=payment_method, note=note, nights=q.nights,
            price_per_night=q.price_per_night, cleaning_fee=q.cleaning_fee,
            service_fee=q.service_fee, total_price=q.total,
            status=Booking.Status.CONFIRMED, confirmed_at=timezone.now(),
        )
        NotificationService.booking_created(booking)
        return booking

    @staticmethod
    @transaction.atomic
    def cancel_booking(booking, reason=""):
        was_paid = booking.status == Booking.Status.PAID
        percent = booking.refund_percent()
        booking.cancel(reason)
        refund = None
        if was_paid:
            from apps.payments.services import PaymentService
            refund = PaymentService.refund(booking, percent)
        NotificationService.booking_cancelled(booking)
        return refund

    @staticmethod
    @transaction.atomic
    def assign_unit(booking, unit_id):
        """Chủ nhà xếp phòng cụ thể cho đơn; phòng không được trùng lịch với đơn khác."""
        booking = Booking.objects.select_for_update().get(pk=booking.pk)
        if booking.status not in (Booking.Status.CONFIRMED, Booking.Status.PAID):
            raise DomainError("Chỉ xếp phòng cho đơn đang giữ chỗ hoặc đã thanh toán.")
        if not booking.category_id:
            raise DomainError("Đơn này không gắn loại phòng.")
        unit = AvailabilityService.free_units(booking).filter(pk=unit_id).first()
        if unit is None:
            raise DomainError("Phòng này không thuộc loại phòng của đơn hoặc đã được xếp cho khách khác.",
                              "unit_busy", 409)
        booking.unit, booking.assigned_at = unit, timezone.now()
        booking.save(update_fields=["unit", "assigned_at", "updated_at"])
        NotificationService.unit_assigned(booking)
        return booking
