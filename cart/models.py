"""
Cart and CartItem models.
"""
from django.conf import settings
from django.db import models

class Cart(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cart')
    class Meta:
        db_table = 'cart'
        verbose_name = 'Cart'

    @property
    def total_items(self):
        return self.items.aggregate(s=models.Sum('quantity'))['s'] or 0

    @property
    def total_price(self):
        from django.db.models import F, Sum
        return self.items.annotate(line_total=F('product__price') * F('quantity')).aggregate(s=Sum('line_total'))['s'] or 0

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    class Meta:
        db_table = 'cart_item'
        verbose_name = 'CartItem'
        unique_together = ['cart', 'product']
