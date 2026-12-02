from .models import Notification


class NotificationService:
    """Tạo thông báo cho chủ nhà / khách theo sự kiện của đơn đặt phòng."""

    @staticmethod
    def notify(user, kind, title, message="", booking=None, link=""):
        return Notification.objects.create(user=user, kind=kind, title=title[:200],
                                           message=message[:500], booking=booking, link=link)

    @classmethod
    def booking_created(cls, booking):
        method = booking.get_payment_method_display()
        cat = f" – {booking.category.name}" if booking.category_id else ""
        return cls.notify(
            booking.room.host, Notification.Kind.NEW_BOOKING,
            f"Đơn mới #{booking.id}: {booking.room.title}{cat}",
            f"{booking.guest.full_name} đặt {booking.nights} đêm "
            f"({booking.check_in:%d/%m} → {booking.check_out:%d/%m}), {booking.adults} người lớn"
            f"{f', {booking.children} trẻ em' if booking.children else ''}"
            f"{', mang thú cưng' if booking.has_pets else ''}. Thanh toán: {method}. "
            "Vui lòng xếp phòng cho khách.",
            booking, "/host/bookings")

    @classmethod
    def payment_done(cls, booking, by_guest_claim=False):
        text = ("Khách báo đã chuyển khoản – vui lòng kiểm tra tài khoản ngân hàng."
                if by_guest_claim else "Giao dịch đã được ghi nhận.")
        return cls.notify(booking.room.host, Notification.Kind.PAYMENT,
                          f"Đơn #{booking.id} đã thanh toán {int(booking.total_price):,}đ".replace(",", "."),
                          text, booking, "/host/bookings")

    @classmethod
    def unit_assigned(cls, booking):
        return cls.notify(booking.guest, Notification.Kind.ASSIGNED,
                          f"Đã xếp phòng {', '.join(sorted(u.code for u in booking.units.all()) or [booking.unit.code])} cho đơn #{booking.id}",
                          f"{booking.room.title} – {booking.category.name}. "
                          f"Nhận phòng ngày {booking.check_in:%d/%m/%Y}.",
                          booking, "/trips")

    @classmethod
    def checked_out(cls, booking, codes=None):
        if booking.status != booking.Status.COMPLETED:          # mới trả một phần các phòng
            return cls.notify(booking.guest, Notification.Kind.SYSTEM,
                              f"Đã xác nhận trả phòng {', '.join(codes or [])}",
                              f"Đơn #{booking.id}: các phòng còn lại vẫn giữ cho bạn đến {booking.check_out:%d/%m/%Y}.",
                              booking, "/my-bookings")
        return cls.notify(booking.guest, Notification.Kind.SYSTEM,
                          f"Cảm ơn bạn đã ở {booking.room.title}",
                          "Chủ nhà đã xác nhận bạn trả phòng. Hãy dành chút thời gian đánh giá kỳ nghỉ nhé!",
                          booking, "/my-bookings")

    @classmethod
    def booking_cancelled(cls, booking):
        return cls.notify(booking.room.host, Notification.Kind.CANCELLED,
                          f"Đơn #{booking.id} đã bị hủy",
                          booking.cancel_reason or "Khách hủy đặt phòng.", booking, "/host/bookings")
