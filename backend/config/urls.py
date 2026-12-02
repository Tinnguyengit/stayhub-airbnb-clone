from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.views import (AdminUserViewSet, ChangePasswordView, DeleteAccountView, LoginView,
                                 AccountAvailabilityView, LogoutView, MeView, PasswordResetConfirmView,
                                 PasswordResetRequestView, RegisterView)
from apps.assistant.views import AssistantChatView
from apps.bookings.views import BookingViewSet, HostBookingViewSet
from apps.notifications.views import NotificationViewSet
from apps.payments.views import HostPayoutView
from apps.reviews.views import AdminReviewViewSet, ReviewViewSet
from apps.rooms.views import (AdminRoomViewSet, AmenityViewSet, HostCategoryViewSet, HostPriceRuleViewSet,
                              HostRoomViewSet, RoomViewSet)

router = DefaultRouter()
router.register("amenities", AmenityViewSet, basename="amenity")
router.register("rooms", RoomViewSet, basename="room")
router.register("bookings", BookingViewSet, basename="booking")
router.register("reviews", ReviewViewSet, basename="review")
router.register("host/rooms", HostRoomViewSet, basename="host-room")
router.register("host/bookings", HostBookingViewSet, basename="host-booking")
router.register("host/categories", HostCategoryViewSet, basename="host-category")
router.register("host/price-rules", HostPriceRuleViewSet, basename="host-price-rule")
router.register("notifications", NotificationViewSet, basename="notification")
router.register("admin/users", AdminUserViewSet, basename="admin-user")
router.register("admin/rooms", AdminRoomViewSet, basename="admin-room")
router.register("admin/reviews", AdminReviewViewSet, basename="admin-review")

auth_urls = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("delete-account/", DeleteAccountView.as_view(), name="delete-account"),
    path("password-reset/", PasswordResetRequestView.as_view(), name="password-reset"),
    path("check-availability/", AccountAvailabilityView.as_view(), name="check-availability"),
    path("password-reset/confirm/", PasswordResetConfirmView.as_view(), name="password-reset-confirm"),
]

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/auth/", include(auth_urls)),
    path("api/payments/", include("apps.payments.urls")),
    path("api/reports/", include("apps.reports.urls")),
    path("api/host/payout/", HostPayoutView.as_view(), name="host-payout"),
    path("api/assistant/chat/", AssistantChatView.as_view(), name="assistant-chat"),
    path("api/", include(router.urls)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.MEDIA_STORAGE == "db" or (settings.SERVE_MEDIA and not settings.DEBUG):
    # Bản deploy miễn phí không có máy chủ tệp riêng → Django phục vụ ảnh /media/ (CSDL trước, rồi ổ đĩa)
    from django.urls import re_path
    from apps.common.views import media_view
    urlpatterns.insert(0, re_path(r"^media/(?P<path>.*)$", media_view))


if settings.FRONTEND_DIST.exists():
    # Mọi đường dẫn còn lại trả về index.html của React (React Router xử lý phía trình duyệt)
    from django.http import FileResponse
    from django.urls import re_path
    from django.views.decorators.cache import never_cache

    @never_cache
    def spa_index(request, *args, **kwargs):
        return FileResponse(open(settings.FRONTEND_DIST / "index.html", "rb"), content_type="text/html")

    urlpatterns += [re_path(r"^(?!api/|media/|static/|django-admin/).*$", spa_index)]
