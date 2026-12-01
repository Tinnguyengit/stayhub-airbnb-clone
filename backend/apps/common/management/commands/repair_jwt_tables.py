"""
python manage.py repair_jwt_tables
Dọn bảng token_blacklist được tạo dở bởi chuỗi migration gốc của SimpleJWT
(lỗi SQL Server 5074 khi ALTER cột token_id). Chỉ xóa 2 bảng lưu token đăng
nhập (người dùng chỉ cần đăng nhập lại), không đụng tới dữ liệu nghiệp vụ.
"""
from django.core.management.base import BaseCommand
from django.db import connection

TABLES = ["token_blacklist_blacklistedtoken", "token_blacklist_outstandingtoken"]


class Command(BaseCommand):
    help = "Sửa trạng thái migration token_blacklist trên SQL Server"

    def handle(self, *args, **opts):
        existing = set(connection.introspection.table_names())
        if "django_migrations" not in existing:
            self.stdout.write("CSDL mới – không cần sửa.")
            return
        with connection.cursor() as c:
            c.execute("SELECT name FROM django_migrations WHERE app = %s", ["token_blacklist"])
            applied = {r[0] for r in c.fetchall()}
        if applied <= {"0001_initial"} and (not applied or set(TABLES) <= existing):
            self.stdout.write(self.style.SUCCESS("token_blacklist đã ở trạng thái đúng."))
            return
        with connection.cursor() as c:
            for t in TABLES:                         # bảng con trước, bảng cha sau
                if t in existing:
                    c.execute(f"DROP TABLE {connection.ops.quote_name(t)}")
            c.execute("DELETE FROM django_migrations WHERE app = %s", ["token_blacklist"])
        self.stdout.write(self.style.SUCCESS(
            f"Đã dọn token_blacklist (migration cũ: {sorted(applied)}). Chạy lại migrate."))
