"""Bỏ tích VNPay cho tất cả căn hộ hiện có (chủ nhà vẫn tự bật lại được trong trang sửa phòng)."""
from django.db import migrations


def forwards(apps, schema_editor):
    apps.get_model("rooms", "Room").objects.update(accept_vnpay=False)


class Migration(migrations.Migration):
    dependencies = [("rooms", "0003_bank_transfer_only")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
