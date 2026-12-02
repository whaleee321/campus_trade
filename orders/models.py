"""
Order model.
"""
from django.conf import settings
from django.db import models

class Order(models.Model):
    class Status(models.IntegerChoices):
        PENDING_PAY = 0
        PENDING_SHIP = 1
        PENDING_RECEIVE = 2
        COMPLETED = 3
        CANCELLED = 4

    class TransactionMethod(models.IntegerChoices):
        MEETUP = 0
        LOCKER = 1

    order_no = models.CharField(max_length=20, unique=True)
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='buy_orders')
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sell_orders')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='orders')
    quantity = models.IntegerField(default=1)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    transaction_method = models.SmallIntegerField(choices=TransactionMethod.choices)
    seller_phone = models.CharField(max_length=11)
    buyer_phone = models.CharField(max_length=11)
    status = models.SmallIntegerField(choices=Status.choices, default=Status.PENDING_PAY)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'order'
        verbose_name = 'Order'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['buyer', 'status']), models.Index(fields=['seller', 'status'])]

    def __str__(self):
        return f'Order {self.order_no}'

    @classmethod
    def generate_order_no(cls):
        from django.utils import timezone
        today = timezone.now().strftime('%Y%m%d')
        prefix = today
        last = cls.objects.filter(order_no__startswith=prefix).order_by('-order_no').first()
        seq = int(last.order_no[-4:]) + 1 if last else 1
        return f'{prefix}{seq:04d}'
