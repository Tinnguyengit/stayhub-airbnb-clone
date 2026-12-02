def media_view(request, path):
    """Phục vụ /media/<path>: ảnh trong CSDL (DatabaseStorage) trước, sau đó tới ảnh trên ổ đĩa."""
    from django.conf import settings
    from django.http import HttpResponse, HttpResponseNotModified
    from django.views.static import serve

    from .models import StoredFile

    row = StoredFile.objects.filter(name=path).only("content", "content_type", "size").first()
    if row is None:
        return serve(request, path, document_root=settings.MEDIA_ROOT)
    etag = f'"{row.pk}-{row.size}"'
    if request.headers.get("If-None-Match") == etag:
        return HttpResponseNotModified()
    resp = HttpResponse(bytes(row.content), content_type=row.content_type)
    resp["Content-Length"] = str(row.size)
    resp["ETag"] = etag
    resp["Cache-Control"] = "public, max-age=31536000, immutable"   # tên tệp không đổi nội dung
    return resp
