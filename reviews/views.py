"""
Review views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from orders.models import Order
from .models import Review


@login_required
def review_create_view(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    if order.status != Order.Status.COMPLETED:
        messages.error(request, '只能评价已完成的订单')
        return redirect('orders:order_detail', pk=order.pk)
    if order.buyer != request.user and order.seller != request.user:
        messages.error(request, '无权评价此订单')
        return redirect('orders:order_list')
    if hasattr(order, 'review'):
        messages.info(request, '该订单已评价')
        return redirect('orders:order_detail', pk=order.pk)

    if request.method == 'POST':
        rating = int(request.POST.get('rating', 5))
        content = request.POST.get('content', '').strip()
        if rating < 1 or rating > 5:
            messages.error(request, '评分需在1-5之间')
            return render(request, 'reviews/create.html', {'order': order})
        if not content or len(content) > 500:
            messages.error(request, '评价内容需要1-500字')
            return render(request, 'reviews/create.html', {'order': order})

        to_user = order.seller if request.user == order.buyer else order.buyer
        Review.objects.create(
            order=order, from_user=request.user, to_user=to_user,
            product=order.product, rating=rating, content=content,
        )

        # Update credit score: (rating - 3) * 2, clamped to 0-200
        delta = (rating - 3) * 2
        to_user.credit_score = max(0, min(200, to_user.credit_score + delta))
        to_user.save(update_fields=['credit_score'])

        messages.success(request, '评价成功！')
        return redirect('orders:order_detail', pk=order.pk)

    return render(request, 'reviews/create.html', {'order': order})


@login_required
def review_list_view(request, user_id):
    from users.models import User
    target_user = get_object_or_404(User, pk=user_id)
    reviews = target_user.received_reviews.select_related('from_user', 'product').all()
    return render(request, 'reviews/list.html', {
        'target_user': target_user, 'reviews': reviews,
    })
