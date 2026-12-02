"""
Product views: list, detail, create, edit, off-shelf, admin review
"""
import json
import os as _os
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView
from .models import Product, Category


class ProductListView(ListView):
    model = Product
    template_name = 'products/list.html'
    context_object_name = 'products'
    paginate_by = 12

    def get_queryset(self):
        qs = Product.objects.filter(status=Product.Status.ACTIVE).select_related('seller', 'category')
        q = self.request.GET.get('q', '').strip()
        cat = self.request.GET.get('cat', '')
        sort = self.request.GET.get('sort', 'latest')
        min_price = self.request.GET.get('min_price', '')
        max_price = self.request.GET.get('max_price', '')
        method = self.request.GET.get('method', '')
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        if cat:
            qs = qs.filter(category_id=int(cat))
        if min_price:
            qs = qs.filter(price__gte=float(min_price))
        if max_price:
            qs = qs.filter(price__lte=float(max_price))
        if method:
            qs = qs.filter(transaction_method=int(method))
        if sort == 'price_asc':
            qs = qs.order_by('price')
        elif sort == 'price_desc':
            qs = qs.order_by('-price')
        else:
            qs = qs.order_by('-publish_time')
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['categories'] = Category.objects.filter(parent=None).prefetch_related('children')
        ctx['search_params'] = {
            'q': self.request.GET.get('q', ''),
            'cat': self.request.GET.get('cat', ''),
            'sort': self.request.GET.get('sort', 'latest'),
            'min_price': self.request.GET.get('min_price', ''),
            'max_price': self.request.GET.get('max_price', ''),
            'method': self.request.GET.get('method', ''),
        }
        return ctx


class ProductDetailView(DetailView):
    model = Product
    template_name = 'products/detail.html'
    context_object_name = 'product'

    def get_queryset(self):
        return Product.objects.select_related('seller', 'category')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['reviews'] = self.object.reviews.select_related('from_user').all()[:10]
        return ctx


# Chinese sensitive word list - in production, load from file/DB
_SENSITIVE_WORDS = [
    '政治', '色情', '赌博', '毒品', '枪支', '诈骗',
    '传销', '邪教', '违禁品', '假币', '走私',
    '刷单', '高利贷', '赌博机', '迷药', '打胎药',
    '代考', '替考', '买答案', '四六级答案', '大学答案',
]


def _has_sensitive_word(text):
    """Check if text contains any sensitive words"""
    if not text:
        return False
    text_lower = text.lower()
    for word in _SENSITIVE_WORDS:
        if word in text or word in text_lower:
            return True
    return False


@login_required
def product_create_view(request):
    if not request.user.is_verified:
        messages.warning(request, '请先完成实名认证后再发布商品')
        return redirect('users:verify')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        category_id = request.POST.get('category', '')
        price = request.POST.get('price', '').strip()
        original_price = request.POST.get('original_price', '').strip()
        description = request.POST.get('description', '').strip()
        transaction_method = request.POST.get('transaction_method', '0')
        condition = request.POST.get('condition', '').strip()
        stock = request.POST.get('stock', '1').strip()
        images = request.FILES.getlist('images')

        errors = {}

        if not title or len(title) > 50:
            errors['title'] = '请输入1-50字标题'
        elif _has_sensitive_word(title):
            errors['title'] = '标题包含违规关键词，请修改'
        if not price:
            errors['price'] = '请输入价格'
        else:
            try:
                price_val = float(price)
                if price_val <= 0 or price_val > 99999:
                    errors['price'] = '价格需在0.01-99999之间'
            except ValueError:
                errors['price'] = '价格输入不合法'
        if not description:
            errors['description'] = '请输入详细描述'
        elif _has_sensitive_word(description):
            errors['description'] = '描述包含违规关键词，请修改'

        image_urls = []
        if images:
            for img in images:
                if img.size > 5 * 1024 * 1024:
                    errors['images'] = f'图片 {img.name} 超过5MB限制'
                    break
                if img.content_type not in ('image/jpeg', 'image/png'):
                    errors['images'] = '仅支持 JPG/PNG 格式'
                    break
                image_urls.append(img)
            if len(image_urls) > 9:
                errors['images'] = '最多上传9张图片'

        if errors:
            return render(request, 'products/create.html', {
                'errors': errors, 'data': request.POST,
                'categories': Category.objects.all(),
            })

        product = Product.objects.create(
            seller=request.user,
            category_id=int(category_id) if category_id else None,
            title=title, price=price_val,
            original_price=float(original_price) if original_price else None,
            description=description,
            transaction_method=int(transaction_method),
            condition=condition, stock=int(stock) if stock else 1,
            status=Product.Status.PENDING,
        )

        saved_urls = []
        import uuid
        for img in image_urls:
            ext = _os.path.splitext(img.name)[1]
            filename = f'products/{uuid.uuid4().hex}{ext}'
            filepath = settings.MEDIA_ROOT / filename
            filepath.parent.mkdir(parents=True, exist_ok=True)
            with open(filepath, 'wb+') as f:
                for chunk in img.chunks():
                    f.write(chunk)
            saved_urls.append(settings.MEDIA_URL + filename)
        product.image_urls = json.dumps(saved_urls)
        product.save(update_fields=['image_urls'])

        messages.success(request, '商品发布成功！等待管理员审核后即可展示。')
        return redirect('products:product_detail', pk=product.pk)

    return render(request, 'products/create.html', {
        'categories': Category.objects.all(),
    })


@login_required
def product_edit_view(request, pk):
    """编辑商品 - 补全所有字段的校验"""
    product = get_object_or_404(Product, pk=pk, seller=request.user)

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        price = request.POST.get('price', '').strip()
        original_price = request.POST.get('original_price', '').strip()
        description = request.POST.get('description', '').strip()
        category_id = request.POST.get('category', '')
        condition = request.POST.get('condition', '').strip()
        stock = request.POST.get('stock', str(product.stock)).strip()
        transaction_method = request.POST.get('transaction_method', str(product.transaction_method)).strip()

        errors = {}

        if not title or len(title) > 50:
            errors['title'] = '请输入1-50字标题'
        elif _has_sensitive_word(title):
            errors['title'] = '标题包含违规关键词，请修改'
        if not price:
            errors['price'] = '请输入价格'
        else:
            try:
                price_val = float(price)
                if price_val <= 0 or price_val > 99999:
                    errors['price'] = '价格需在0.01-99999之间'
            except ValueError:
                errors['price'] = '价格输入不合法'
        if not description:
            errors['description'] = '请输入详细描述'
        elif _has_sensitive_word(description):
            errors['description'] = '描述包含违规关键词，请修改'

        if errors:
            return render(request, 'products/edit.html', {
                'errors': errors,
                'product': product,
                'categories': Category.objects.all(),
            })

        product.title = title
        product.price = price_val
        product.description = description
        product.original_price = float(original_price) if original_price else None
        product.condition = condition
        product.stock = int(stock) if stock else product.stock
        product.transaction_method = int(transaction_method)
        if category_id:
            product.category_id = int(category_id)
        product.save()

        messages.success(request, '商品信息已更新')
        return redirect('products:product_detail', pk=product.pk)

    return render(request, 'products/edit.html', {
        'product': product,
        'categories': Category.objects.all(),
    })


@login_required
def product_off_shelf_view(request, pk):
    product = get_object_or_404(Product, pk=pk, seller=request.user)
    if request.method == 'POST':
        product.status = Product.Status.OFF_SHELF
        product.save()
        messages.success(request, '商品已下架')
    return redirect('products:product_detail', pk=product.pk)


@login_required
def admin_review_list_view(request):
    if not request.user.is_admin:
        messages.error(request, '无权限')
        return redirect('products:product_list')
    products = Product.objects.filter(status=Product.Status.PENDING).select_related('seller').order_by('publish_time')
    return render(request, 'products/admin_review_list.html', {'products': products})


@login_required
def admin_review_detail_view(request, pk):
    if not request.user.is_admin:
        messages.error(request, '无权限')
        return redirect('products:product_list')
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        action = request.POST.get('action', '')
        if action == 'approve':
            product.status = Product.Status.ACTIVE
            product.reject_reason = ''
            messages.success(request, f'"{product.title}" 已审核通过并上架')
        elif action == 'reject':
            product.status = Product.Status.REJECTED
            product.reject_reason = request.POST.get('reason', '')[:255]
            messages.warning(request, f'"{product.title}" 已驳回')
        product.save()
        return redirect('products:admin_review_list')
    return render(request, 'products/admin_review_detail.html', {'product': product})
