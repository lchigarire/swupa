from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """A Swupa account. People sign in with their phone number (OTP), so it is unique."""

    phone = models.CharField(max_length=20, unique=True, null=True, blank=True)
    city = models.CharField(max_length=60, blank=True, default="Harare")
    is_verified_seller = models.BooleanField(default=False)
    preferred_language = models.CharField(
        max_length=2, choices=[("en", "English"), ("sn", "Shona"), ("nd", "Ndebele")], default="en"
    )

    def __str__(self):
        return self.get_full_name() or self.username


class SellerVerification(models.Model):
    """ID photo + selfie a seller submits; an admin approves it and the seller gets the badge."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="verifications")
    id_photo = models.ImageField(upload_to="verification/ids/")
    selfie = models.ImageField(upload_to="verification/selfies/")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    reviewer_note = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.user} ({self.get_status_display()})"
