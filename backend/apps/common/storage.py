"""
DatabaseStorage – nơi lưu tệp tải lên cho bản deploy miễn phí.

- Ghi: tệp mới được lưu vào bảng common_storedfile (ảnh lớn được thu nhỏ tối đa 1600 px trước khi lưu).
- Đọc / kiểm tra / xóa: tìm trong CSDL trước, không có thì tìm trên ổ đĩa (ảnh mẫu do prepare_media chuẩn bị).
- URL giữ nguyên dạng /media/<tên tệp>; view media_view phục vụ cả hai nguồn.
Bật bằng MEDIA_STORAGE=db (mặc định khi chạy trên Render); máy cá nhân vẫn lưu ra thư mục media/.
"""
import io
import mimetypes

from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible

MAX_SIDE = 1600


def shrink_image(data, name):
    """Thu nhỏ ảnh quá lớn (ảnh chụp điện thoại) để CSDL không phình to; giữ nguyên định dạng."""
    try:
        from PIL import Image, ImageOps
        im = Image.open(io.BytesIO(data))
        fmt = (im.format or "").upper()
        if fmt not in ("JPEG", "PNG", "WEBP") or (max(im.size) <= MAX_SIDE and len(data) <= 900_000):
            return data
        im = ImageOps.exif_transpose(im)
        im.thumbnail((MAX_SIDE, MAX_SIDE))
        out = io.BytesIO()
        if fmt == "JPEG":
            im.convert("RGB").save(out, "JPEG", quality=85, optimize=True, progressive=True)
        elif fmt == "WEBP":
            im.save(out, "WEBP", quality=85)
        else:
            im.save(out, "PNG", optimize=True)
        return out.getvalue() if out.tell() < len(data) else data
    except Exception:
        return data


@deconstructible
class DatabaseStorage(FileSystemStorage):
    def _model(self):
        from .models import StoredFile
        return StoredFile

    def _save(self, name, content):
        content.seek(0)
        data = shrink_image(content.read(), name)
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        self._model().objects.update_or_create(name=name, defaults={"content": data, "content_type": ctype, "size": len(data)})
        return name

    def _row(self, name):
        return self._model().objects.filter(name=name).first()

    def _open(self, name, mode="rb"):
        row = self._row(name)
        if row is not None:
            f = ContentFile(bytes(row.content), name=name)
            return f
        return super()._open(name, mode)

    def exists(self, name):
        return self._model().objects.filter(name=name).exists() or super().exists(name)

    def size(self, name):
        row = self._model().objects.filter(name=name).values_list("size", flat=True).first()
        return row if row is not None else super().size(name)

    def delete(self, name):
        if name:
            self._model().objects.filter(name=name).delete()
            if super().exists(name):
                super().delete(name)
