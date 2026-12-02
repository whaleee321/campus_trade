"""
Custom User model for campus trade platform.
"""
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, student_id, password=None, **extra_fields):
        if not student_id:
            raise ValueError('Student ID required')
        user = self.model(student_id=student_id, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, student_id, password=None, **extra_fields):
        extra_fields.setdefault('role', User.Role.ADMIN)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_verified', True)
        return self.create_user(student_id, password, **extra_fields)


class User(AbstractUser):
    class Role(models.IntegerChoices):
        STUDENT = 0
        ADMIN = 1

    class Status(models.IntegerChoices):
        NORMAL = 0
        FROZEN = 1

    username = None
    student_id = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=20)
    phone = models.CharField(max_length=11)
    credit_score = models.IntegerField(default=100)
    role = models.SmallIntegerField(choices=Role.choices, default=Role.STUDENT)
    status = models.SmallIntegerField(choices=Status.choices, default=Status.NORMAL)
    real_name = models.CharField(max_length=20, blank=True, default='')
    id_card = models.CharField(max_length=255, blank=True, default='')
    college = models.CharField(max_length=50, blank=True, default='')
    is_verified = models.BooleanField(default=False)
    login_attempts = models.IntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    USERNAME_FIELD = 'student_id'
    REQUIRED_FIELDS = ['name', 'phone']

    objects = UserManager()

    class Meta:
        db_table = 'user'
        verbose_name = 'User'
        ordering = ['-date_joined']

    def __str__(self):
        return f'{self.name}({self.student_id})'

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN

    @property
    def is_locked(self):
        if self.locked_until and timezone.now() < self.locked_until:
            return True
        return False

    def record_failed_login(self):
        self.login_attempts += 1
        if self.login_attempts >= 5:
            self.locked_until = timezone.now() + timezone.timedelta(minutes=15)
        self.save(update_fields=['login_attempts', 'locked_until'])

    def reset_login_attempts(self):
        self.login_attempts = 0
        self.locked_until = None
        self.save(update_fields=['login_attempts', 'locked_until'])
