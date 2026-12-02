"""
Cart views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from .models import Cart, CartItem
from products.models import Product

@login_required
def cart_view(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    items = cart.items.select_related('product__seller').all()
    return render(request, 'cart/cart.html', {'cart': cart, 'items': items})

@login_required
def cart_add(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if product.seller == request.user:
        messages.error(request, 'Cannot add your own product')
        return redirect('products:product_detail', pk=product_id)
    cart, _ = Cart.objects.get_or_create(user=request.user)
    item, created = CartItem.objects.get_or_create(cart=cart, product=product, defaults={'quantity': 1})
    if not created:
        item.quantity += 1
        item.save()
    messages.success(request, f'Added: {product.title}')
    return redirect('cart:cart_view')

@login_required
def cart_update(request, item_id):
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    if request.method == 'POST':
        qty = int(request.POST.get('quantity', 1))
        if 1 <= qty <= item.product.stock:
            item.quantity = qty
            item.save()
        else:
            messages.error(request, 'Invalid quantity')
    return redirect('cart:cart_view')

@login_required
def cart_remove(request, item_id):
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    item.delete()
    messages.success(request, 'Removed from cart')
    return redirect('cart:cart_view')
