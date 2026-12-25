from datetime import timedelta

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Contract(models.Model):
    """A single contract owned by one user."""

    class ContractType(models.TextChoices):
        SERVICE = "service", "خدمات"
        SUPPLY = "supply", "توريد"
        MAINTENANCE = "maintenance", "صيانة"
        LEASE = "lease", "إيجار"
        EMPLOYMENT = "employment", "عمل"
        OTHER = "other", "أخرى"

    EXPIRING_SOON_DAYS = 30
    CRITICAL_DAYS = 7

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="contracts",
        verbose_name="المستخدم",
    )
    counterparty = models.CharField("الطرف الثاني", max_length=200)
    contract_type = models.CharField(
        "نوع العقد",
        max_length=20,
        choices=ContractType.choices,
        default=ContractType.SERVICE,
    )
    start_date = models.DateField("تاريخ البداية")
    end_date = models.DateField("تاريخ الانتهاء")
    auto_renew = models.BooleanField("تجديد تلقائي", default=False)
    pdf_file = models.FileField("ملف العقد (PDF)", upload_to="contracts/%Y/%m/", blank=True)
    notes = models.TextField("ملاحظات", blank=True)
    created_at = models.DateTimeField("تاريخ الإضافة", auto_now_add=True)
    updated_at = models.DateTimeField("آخر تحديث", auto_now=True)

    class Meta:
        ordering = ["end_date"]
        verbose_name = "عقد"
        verbose_name_plural = "عقود"

    def __str__(self):
        return f"{self.counterparty} — {self.get_contract_type_display()}"

    def get_absolute_url(self):
        return reverse("contract-detail", args=[self.pk])

    # ---- status helpers -------------------------------------------------
    @property
    def days_left(self):
        """Days until the contract ends. Negative when already expired."""
        return (self.end_date - timezone.localdate()).days

    @property
    def is_expired(self):
        return self.end_date < timezone.localdate()

    @property
    def is_expiring_soon(self):
        return 0 <= self.days_left <= self.EXPIRING_SOON_DAYS

    @property
    def is_critical(self):
        """True when the contract ends within the next 7 days."""
        return 0 <= self.days_left <= self.CRITICAL_DAYS

    @property
    def status(self):
        if self.is_expired:
            return "expired"
        if self.is_expiring_soon:
            return "expiring"
        return "active"

    @property
    def status_label(self):
        return {
            "expired": "منتهي",
            "expiring": "قارب على الانتهاء",
            "active": "نشط",
        }[self.status]

    @property
    def status_badge(self):
        return {"expired": "danger", "expiring": "warning", "active": "success"}[self.status]

    @property
    def days_left_label(self):
        if self.is_expired:
            return f"منتهي منذ {abs(self.days_left)} يوم"
        if self.days_left == 0:
            return "ينتهي اليوم"
        if self.days_left == 1:
            return "ينتهي غدًا"
        return f"باقي {self.days_left} يوم"

    # ---- queryset helpers ----------------------------------------------
    @staticmethod
    def status_filter(status, today=None):
        """Return a dict of ORM lookups for one of the three status buckets."""
        today = today or timezone.localdate()
        soon = today + timedelta(days=Contract.EXPIRING_SOON_DAYS)
        if status == "expired":
            return {"end_date__lt": today}
        if status == "expiring":
            return {"end_date__gte": today, "end_date__lte": soon}
        if status == "active":
            return {"end_date__gt": soon}
        return {}
