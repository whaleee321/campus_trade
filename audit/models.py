"""
Operation audit log model - records all key user actions.
"""
from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """Operation audit log"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='audit_logs'
    )
    module = models.CharField('Module', max_length=50)
    action = models.CharField('Action', max_length=100)
    description = models.TextField('Description', blank=True, default='')
    ip_address = models.GenericIPAddressField('IP', null=True, blank=True)
    created_at = models.DateTimeField('Timestamp', auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'audit_log'
        verbose_name = 'Audit Log'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'module']),
            models.Index(fields=['module', 'created_at']),
        ]

    def __str__(self):
        return f'[{self.module}] {self.user} - {self.action}'


def log_action(user, module, action, description='', ip_address=None):
    """Helper to create an audit log entry asynchronously-like.
    For production, use Celery or a separate thread.
    """
    AuditLog.objects.create(
        user=user,
        module=module,
        action=action,
        description=description[:500] if description else '',
        ip_address=ip_address,
    )
