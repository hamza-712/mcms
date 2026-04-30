"""
Core app models.
Includes TimeStampedModel, Branch, custom User, and AuditLog.
"""

from django.conf import settings
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _


class TimeStampedModel(models.Model):
    """Abstract timestamped model with creator tracking."""
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)s_created'
    )

    class Meta:
        abstract = True


# Backwards compatibility: some apps import BaseModel
class BaseModel(TimeStampedModel):
    class Meta:
        abstract = True


class Branch(models.Model):
    name = models.CharField(max_length=100)
    address = models.TextField(blank=True)
    postcode = models.CharField(max_length=10, blank=True)
    city = models.CharField(max_length=50, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


from .managers import UserManager


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', _('Administrator')
        STAFF = 'STAFF', _('Office Staff')
        AGENT_UK = 'AGENT_UK', _('UK Agent')
        AGENT_PK = 'AGENT_PK', _('Pakistan Agent')
        DRIVER = 'DRIVER', _('Driver')
        CUSTOMER = 'CUSTOMER', _('Customer')

    username = None
    email = models.EmailField(_('email address'), unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STAFF)
    phone = models.CharField(max_length=20, blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name='staff')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    objects = UserManager()

    def __str__(self):
        return self.full_name or self.email

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_staff_member(self):
        return self.role in [self.Role.ADMIN, self.Role.STAFF]

    @property
    def is_agent(self):
        return self.role in [self.Role.AGENT_UK, self.Role.AGENT_PK]

    @property
    def is_customer_user(self):
        return self.role == self.Role.CUSTOMER

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email


class AuditLog(models.Model):
    class Action(models.TextChoices):
        CREATE = 'CREATE', _('Created')
        UPDATE = 'UPDATE', _('Updated')
        DELETE = 'DELETE', _('Deleted')
        STATUS_CHANGE = 'STATUS_CHANGE', _('Status Changed')

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=20, choices=Action.choices)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=50)
    object_repr = models.CharField(max_length=200, blank=True)
    changes = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['model_name', 'object_id']),
            models.Index(fields=['-timestamp']),
        ]

    def __str__(self):
        return f"{self.action} {self.model_name} {self.object_id} by {self.user}"
