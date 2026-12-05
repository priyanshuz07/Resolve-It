import secrets

from django.conf import settings
from django.db import models
from django.utils import timezone

# Unambiguous characters only (no 0/O, 1/I) so numbers are easy to read out.
NUMBER_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generate_complaint_number():
    stamp = timezone.localdate().strftime("%Y%m%d")
    while True:
        suffix = "".join(secrets.choice(NUMBER_ALPHABET) for _ in range(6))
        number = f"RI-{stamp}-{suffix}"
        if not Complaint.objects.filter(number=number).exists():
            return number


class Complaint(models.Model):
    class Category(models.TextChoices):
        ELECTRICITY = "electricity", "Electricity"
        WATER = "water", "Water"
        CLEANLINESS = "cleanliness", "Cleanliness"
        INFRASTRUCTURE = "infrastructure", "Infrastructure"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In Progress"
        RESOLVED = "resolved", "Resolved"

    number = models.CharField(max_length=24, unique=True, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="complaints"
    )
    title = models.CharField(max_length=150)
    category = models.CharField(max_length=20, choices=Category.choices)
    description = models.TextField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.number} – {self.title}"

    def save(self, *args, **kwargs):
        if not self.number:
            self.number = generate_complaint_number()
        super().save(*args, **kwargs)


class ComplaintUpdate(models.Model):
    """One line of a complaint's history: submission, status change or official response."""

    class Kind(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        STATUS = "status", "Status change"
        RESPONSE = "response", "Response"

    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="updates")
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.RESPONSE)
    status = models.CharField(max_length=12, choices=Complaint.Status.choices)
    message = models.TextField()
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self):
        return f"{self.complaint.number}: {self.get_kind_display()}"
