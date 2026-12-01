import urllib.parse
from datetime import date, timedelta

from apps.bookings.models import Booking
from apps.payments.models import Payment

from .base import BaseAPITest, d


class BookingFlowTests(BaseAPITest):
    def book(self, ci=5, co=8, user=None):
        self.login(user or self.guest)
        return self.client.post("/api/bookings/", {"room_id": self.room.id, "check_in": d(ci),
                                                   "check_out": d(co), "num_guests": 2})

    def test_overlap_rejected(self):
        self.assertEqual(self.book(5, 8).status_code, 201)
        self.assertEqual(self.book(7, 10, self.guest2).status_code, 409)   # giao nhau
        self.assertEqual(self.book(4, 6, self.guest2).status_code, 409)
        self.assertEqual(self.book(8, 10, self.guest2).status_code, 201)   # sát ngày trả → OK

    def test_blocked_dates(self):
        self.login(self.host)
        self.client.post(f"/api/host/rooms/{self.room.id}/blocked-dates/",
                         {"start_date": d(10), "end_date": d(12)})
        self.assertEqual(self.book(11, 13).status_code, 409)
        self.assertEqual(self.book(13, 14).status_code, 201)

    def test_invalid_dates_and_guests(self):
        self.assertEqual(self.book(5, 5).status_code, 400)
        self.assertEqual(self.book(-2, 1).status_code, 400)
        self.login(self.guest)
        r = self.client.post("/api/bookings/", {"room_id": self.room.id, "check_in": d(1),
                                                "check_out": d(2), "num_guests": 9})
        self.assertEqual(r.status_code, 400)

    def test_host_cannot_book(self):
        self.assertEqual(self.book(1, 2, self.host).status_code, 403)

    def test_full_flow_confirm_pay_complete_review(self):
        r = self.book(5, 7)
        bid = r.data["id"]
        # Không cần chủ nhà duyệt: còn phòng là giữ chỗ ngay, chờ thanh toán
        self.assertEqual(r.data["status"], "confirmed")
        self.assertEqual(r.data["payment_method"], "vnpay")
        self.assertEqual(r.data["total_price"], "1100000")

        # Thanh toán (cổng mô phỏng ký chữ ký giống VNPay)
        self.login(self.guest)
        r = self.client.post("/api/payments/vnpay/create/", {"booking_id": bid})
        self.assertEqual(r.data["method"], "mock")
        query = urllib.parse.urlparse(r.data["payment_url"]).query
        params = dict(urllib.parse.parse_qsl(query))

        # Sửa số tiền → chữ ký sai
        bad = {**params, "vnp_Amount": "100"}
        r2 = self.client.get("/api/payments/vnpay/return/", bad)
        self.assertFalse(r2.data["success"])
        self.assertEqual(r2.data["rsp_code"], "97")

        r = self.client.get("/api/payments/vnpay/return/", params)
        self.assertTrue(r.data["success"], r.data)
        # IPN gọi lại → idempotent
        self.assertEqual(self.client.get("/api/payments/vnpay/ipn/", params).data["RspCode"], "02")
        self.assertEqual(Booking.objects.get(pk=bid).status, "paid")

        # Chưa ở xong thì chưa được đánh giá
        r = self.client.post("/api/reviews/", {"booking_id": bid, "rating": 5, "comment": "Tốt"})
        self.assertEqual(r.status_code, 400)

        # Giả lập đã qua ngày trả phòng
        Booking.objects.filter(pk=bid).update(check_in=date.today() - timedelta(days=3),
                                              check_out=date.today() - timedelta(days=1))
        r = self.client.post("/api/reviews/", {"booking_id": bid, "rating": 5, "comment": "Tốt"})
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(Booking.objects.get(pk=bid).status, "completed")
        # Không đánh giá 2 lần
        r = self.client.post("/api/reviews/", {"booking_id": bid, "rating": 4, "comment": "Lại"})
        self.assertEqual(r.status_code, 400)

        # Chủ nhà phản hồi
        rid = Booking.objects.get(pk=bid).review.id
        self.login(self.host)
        r = self.client.post(f"/api/reviews/{rid}/reply/", {"reply": "Cảm ơn bạn"})
        self.assertEqual(r.data["host_reply"], "Cảm ơn bạn")

        # Điểm trung bình hiển thị trên phòng
        self.logout()
        self.assertEqual(self.client.get(f"/api/rooms/{self.room.id}/").data["avg_rating"], 5.0)

        # Báo cáo doanh thu
        self.login(self.host)
        today = date.today()
        r = self.client.get(f"/api/reports/revenue/monthly/?year={today.year}")
        self.assertEqual(r.data["total_revenue"], 1100000)
        self.assertEqual(r.data["months"][today.month - 1]["revenue"], 1100000)
        r = self.client.get(f"/api/reports/revenue/by-room/?year={today.year}&month={today.month}")
        self.assertEqual(r.data["rooms"][0]["revenue"], 1100000)
        r = self.client.get(f"/api/reports/revenue/by-room/?year={today.year}&export=csv")
        self.assertIn("Phòng test", r.content.decode("utf-8"))
        self.assertEqual(self.client.get("/api/reports/summary/").data["total_revenue"], 1100000)

    def test_cancel_paid_booking_refunds(self):
        bid = self.book(10, 12).data["id"]
        url = self.client.post("/api/payments/vnpay/create/", {"booking_id": bid}).data["payment_url"]
        params = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        self.client.get("/api/payments/vnpay/return/", params)
        r = self.client.post(f"/api/bookings/{bid}/cancel/", {"reason": "Bận"})
        self.assertEqual(r.data["status"], "cancelled")
        self.assertEqual(r.data["refund_amount"], 1100000)   # hủy trước ≥3 ngày → 100%
        self.assertEqual(Payment.objects.get(booking_id=bid).status, "refunded")
        # Sau khi hủy, người khác đặt được
        self.assertEqual(self.book(10, 12, self.guest2).status_code, 201)

    def test_invalid_transition(self):
        bid = self.book(3, 4).data["id"]
        self.login(self.host)
        # Đơn đã giữ chỗ → không “xác nhận” lại, không “từ chối”, chưa thể hoàn thành
        self.assertEqual(self.client.post(f"/api/host/bookings/{bid}/confirm/").status_code, 400)
        self.assertEqual(self.client.post(f"/api/host/bookings/{bid}/reject/").status_code, 400)
        self.assertEqual(self.client.post(f"/api/host/bookings/{bid}/complete/").status_code, 400)

    def test_guest_only_sees_own_bookings(self):
        self.book(3, 4)
        self.login(self.guest2)
        self.assertEqual(self.client.get("/api/bookings/").data["count"], 0)
