"""
Order views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, F
from django.shortcuts import render, redirect, get_object_or_404
from .models import Order
from products.models import Product


@login_required
def order_list_view(request):
    status = request.GET.get('status', '')
    qs = Order.objects.filter(
        Q(buyer=request.user) | Q(seller=request.user)
    ).select_related('buyer', 'seller', 'product')
    if status != '':
        qs = qs.filter(status=int(status))
    return render(request, 'orders/list.html', {'orders': qs, 'current_status': status})


@login_required
def order_create_view(request):
    """Create order - now validates stock quantity"""
    if request.method == 'POST':
        product_id = request.POST.get('product_id', '')
        quantity = int(request.POST.get('quantity', 1))
        product = get_object_or_404(Product, pk=product_id)

        if product.seller == request.user:
            messages.error(request, '不能购买自己的商品')
            return redirect('products:product_detail', pk=product_id)

        if product.status != Product.Status.ACTIVE:
            messages.error(request, '该商品当前不可购买')
            return redirect('products:product_detail', pk=product_id)

        if quantity > product.stock:
            messages.error(request, f'库存不足（仅剩 {product.stock} 件）')
            return redirect('products:product_detail', pk=product_id)

        order = Order.objects.create(
            order_no=Order.generate_order_no(),
            buyer=request.user, seller=product.seller, product=product,
            quantity=quantity, total_price=product.price * quantity,
            transaction_method=product.transaction_method,
            seller_phone=product.seller.phone,
            buyer_phone=request.user.phone,
        )

        # Reduce stock
        product.stock -= quantity
        product.save(update_fields=['stock'])

        # Clear cart item
        from cart.models import CartItem
        CartItem.objects.filter(cart__user=request.user, product=product).delete()

        messages.success(request, f'下单成功！订单号：{order.order_no}')
        return redirect('orders:order_detail', pk=order.pk)

    return redirect('products:product_list')


@login_required
def order_detail_view(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.buyer != request.user and order.seller != request.user:
        messages.error(request, '无权查看此订单')
        return redirect('orders:order_list')
    return render(request, 'orders/detail.html', {'order': order})


@login_required
def order_status_update_view(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method != 'POST':
        return redirect('orders:order_detail', pk=pk)

    new_status = int(request.POST.get('status', ''))

    if new_status == Order.Status.PENDING_SHIP and order.status == Order.Status.PENDING_PAY:
        if order.buyer != request.user:
            messages.error(request, '只有买家可以付款')
            return redirect('orders:order_detail', pk=pk)
        order.status = Order.Status.PENDING_SHIP
        order.save()
        messages.success(request, '支付成功！请等待卖家发货。')

    elif new_status == Order.Status.PENDING_RECEIVE and order.status == Order.Status.PENDING_SHIP:
        if order.seller != request.user:
            messages.error(request, '只有卖家可以发货')
            return redirect('orders:order_detail', pk=pk)
        order.status = Order.Status.PENDING_RECEIVE
        order.save()
        messages.success(request, '已确认发货！')

    elif new_status == Order.Status.COMPLETED and order.status == Order.Status.PENDING_RECEIVE:
        if order.buyer != request.user:
            messages.error(request, '只有买家可以确认收货')
            return redirect('orders:order_detail', pk=pk)
        order.status = Order.Status.COMPLETED
        order.product.status = Product.Status.SOLD
        order.product.save()
        order.save()
        messages.success(request, '交易完成！可以去评价了。')

    else:
        messages.error(request, '无效的状态转换')

    return redirect('orders:order_detail', pk=pk)


@login_required
def order_cancel_view(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        if order.status in [Order.Status.PENDING_PAY, Order.Status.PENDING_SHIP]:
            if order.buyer == request.user:
                # Restore stock
                order.product.stock += order.quantity
                order.product.save(update_fields=['stock'])
                order.status = Order.Status.CANCELLED
                order.save()
                messages.success(request, '订单已取消，库存已恢复')
            else:
                messages.error(request, '只有买家可以取消订单')
        else:
            messages.error(request, '当前状态不可取消')
    return redirect('orders:order_detail', pk=pk)
