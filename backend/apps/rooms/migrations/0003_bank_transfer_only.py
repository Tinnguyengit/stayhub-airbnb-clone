"""Chuyển sang chỉ nhận chuyển khoản ngân hàng (VNPay tạm tắt bằng ENABLED_PAYMENT_METHODS).

- Không sửa cờ accept_vnpay của chủ nhà (giữ nguyên để bật lại sau).
- Bật accept_bank_transfer cho mọi căn hộ có chủ nhà đã khai báo tài khoản ngân hàng.
- Tài khoản demo host5 chưa có tài khoản nhận tiền -> thêm tài khoản mẫu để căn hộ vẫn đặt được.
"""
from django.db import migrations


def forwards(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    HostPayout = apps.get_model("accounts", "HostPayout")
    Room = apps.get_model("rooms", "Room")
    h5 = User.objects.filter(email="host5@airbnb.local").first()
    if h5 and not HostPayout.objects.filter(user=h5).exists():
        HostPayout.objects.create(user=h5, bank_bin="970405", bank_name="Agribank",
                                  account_no="5100205123456", account_name="VO MINH DUC")
    host_ids = HostPayout.objects.exclude(account_no="").exclude(bank_bin="").values_list("user_id", flat=True)
    Room.objects.filter(host_id__in=list(host_ids)).update(accept_bank_transfer=True)


class Migration(migrations.Migration):
    dependencies = [
        ("rooms", "0002_room_accept_bank_transfer_and_more"),
        ("accounts", "0003_password_reset_code"),
    ]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
