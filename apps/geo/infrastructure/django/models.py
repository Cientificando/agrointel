from django.db import models


class Province(models.Model):
    code = models.SlugField("código", max_length=32, unique=True)
    name = models.CharField("nome", max_length=64, unique=True)

    class Meta:
        verbose_name = "província"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class Municipality(models.Model):
    province = models.ForeignKey(Province, on_delete=models.PROTECT, related_name="municipalities")
    name = models.CharField("nome", max_length=64)

    class Meta:
        verbose_name = "município"
        ordering = ("province__name", "name")
        constraints = [models.UniqueConstraint(fields=["province", "name"], name="unique_municipality")]

    def __str__(self) -> str:
        return f"{self.name} ({self.province})"
