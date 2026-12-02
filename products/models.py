"""
Product models: Category + Product
"""
from django.conf import settings
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=20)
    parent = models.ForeignKey(
        'self', on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='children'
    )

    class Meta:
        db_table = 'category'
        verbose_name = 'Category'

    def __str__(self):
        return f'{self.parent.name} > {self.name}' if self.parent else self.name

    @property
    def is_top_level(self):
        return self.parent is None


class Product(models.Model):
    class Status(models.IntegerChoices):
        PENDING = 0
        ACTIVE = 1
        SOLD = 2
        OFF_SHELF = 3
        REJECTED = 4

    class TransactionMethod(models.IntegerChoices):
        MEETUP = 0
        LOCKER = 1

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='products'
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL,
        null=True, related_name='products'
    )
    title = models.CharField(max_length=50)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    original_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    description = models.TextField()
    image_urls = models.TextField(blank=True, default='[]')
    transaction_method = models.SmallIntegerField(
        choices=TransactionMethod.choices, default=TransactionMethod.MEETUP
    )
    status = models.SmallIntegerField(
        choices=Status.choices, default=Status.PENDING
    )
    stock = models.IntegerField(default=1)
    condition = models.CharField(max_length=20, blank=True, default='')
    reject_reason = models.CharField(max_length=255, blank=True, default='')
    publish_time = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'product'
        verbose_name = 'Product'
        ordering = ['-publish_time']
        indexes = [
            models.Index(fields=['status', 'publish_time']),
            models.Index(fields=['category', 'status']),
        ]

    def __str__(self):
        return f'{self.title} {self.price}'

    @property
    def image_list(self):
        import json
        try:
            return json.loads(self.image_urls)
        except (json.JSONDecodeError, TypeError):
            return []

    @property
    def is_active(self):
        return self.status == self.Status.ACTIVE
    @property
    def is_active(self):
        return self.status == self.Status.ACTIVE
