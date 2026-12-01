from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsHost(BasePermission):
    message = "Chỉ chủ nhà mới được thực hiện thao tác này."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and (u.is_host or u.is_admin_role))


class IsGuest(BasePermission):
    message = "Chỉ khách thuê mới được thực hiện thao tác này."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.is_guest)


class IsAdminRole(BasePermission):
    message = "Chỉ quản trị viên mới được thực hiện thao tác này."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.is_admin_role)


class IsOwnerOrReadOnly(BasePermission):
    """Đối tượng có thuộc tính owner_field (mặc định 'host') mới được sửa."""

    owner_field = "host"

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        field = getattr(view, "owner_field", self.owner_field)
        return getattr(obj, field) == request.user
