from django.db import models


class TimeStampedModel(models.Model):
    """Lớp cơ sở trừu tượng: mọi entity kế thừa đều có created_at / updated_at."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
