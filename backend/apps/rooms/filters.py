import django_filters
from django.db.models import Q

from .models import Room
from .services import AvailabilityService


class RoomFilter(django_filters.FilterSet):
    """Bộ lọc tìm kiếm phòng: địa điểm, giá, số khách, loại phòng, tiện ích, ngày trống."""

    city = django_filters.CharFilter(field_name="city", lookup_expr="icontains")
    location = django_filters.CharFilter(method="filter_location")
    min_price = django_filters.NumberFilter(field_name="price_per_night", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price_per_night", lookup_expr="lte")
    guests = django_filters.NumberFilter(method="filter_guests")
    rooms = django_filters.NumberFilter(method="filter_rooms")
    children = django_filters.NumberFilter(method="filter_children")
    pets = django_filters.BooleanFilter(method="filter_pets")
    bedrooms = django_filters.NumberFilter(field_name="bedrooms", lookup_expr="gte")
    room_type = django_filters.ChoiceFilter(choices=Room.RoomType.choices)
    amenities = django_filters.BaseInFilter(method="filter_amenities")
    check_in = django_filters.DateFilter(method="filter_noop")
    check_out = django_filters.DateFilter(method="filter_noop")

    class Meta:
        model = Room
        fields = ["city", "room_type"]

    def filter_location(self, qs, name, value):
        return qs.filter(Q(city__icontains=value) | Q(address__icontains=value)
                         | Q(title__icontains=value))

    def filter_amenities(self, qs, name, value):
        # Phòng phải có TẤT CẢ tiện ích được chọn
        for amenity_id in value:
            qs = qs.filter(amenities__id=amenity_id)
        return qs.distinct()

    def _rooms_need(self):
        try:
            return max(1, min(int(self.data.get("rooms") or 1), 10))
        except (TypeError, ValueError):
            return 1

    def filter_rooms(self, qs, name, value):
        # Có loại phòng với đủ số phòng (khi chưa chọn ngày); có ngày thì kiểm tra phòng trống ở `qs`
        need = self._rooms_need()
        if need <= 1:
            return qs
        from django.db.models import Count
        from .models import RoomCategory
        ok = (RoomCategory.objects.filter(is_active=True)
              .annotate(n=Count("units", filter=Q(units__is_active=True))).filter(n__gte=need).values("room_id"))
        return qs.filter(id__in=ok)

    def filter_guests(self, qs, name, value):
        # Còn ít nhất một loại phòng đủ sức chứa (chia đều cho số phòng đặt)
        need = self._rooms_need()
        if need > 1:
            value = -(-int(value) // need)          # làm tròn lên số khách mỗi phòng
        return qs.filter(Q(categories__is_active=True, categories__max_guests__gte=value)
                         | Q(categories__isnull=True, max_guests__gte=value)).distinct()

    def filter_children(self, qs, name, value):
        return qs.filter(allow_children=True) if value and value > 0 else qs

    def filter_pets(self, qs, name, value):
        return qs.filter(allow_pets=True) if value else qs

    def filter_noop(self, qs, name, value):
        return qs

    @property
    def qs(self):
        qs = super().qs
        ci = self.form.cleaned_data.get("check_in") if hasattr(self.form, "cleaned_data") else None
        co = self.form.cleaned_data.get("check_out") if hasattr(self.form, "cleaned_data") else None
        if ci and co and ci < co:
            qs = AvailabilityService.filter_available_rooms(qs, ci, co, self._rooms_need())
        return qs
