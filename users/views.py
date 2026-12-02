"""
User views: register, login, logout, profile, verify
"""
import re
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.utils import timezone
from .models import User


def _check_id_card_luhn(id_str):
    """GB 11643-1999 身份证第18位校验码算法"""
    weights = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
    check_codes = '10X98765432'
    try:
        s = sum(int(id_str[i]) * weights[i] for i in range(17))
        return id_str[17].upper() == check_codes[s % 11]
    except (ValueError, IndexError):
        return False


def _get_colleges():
    """Return college list (can be moved to DB later)"""
    return [
        '计算机科学与技术学院',
        '软件学院',
        '电子信息工程学院',
        '数学与统计学院',
        '物理学院',
        '化学学院',
        '经济管理学院',
        '外国语学院',
        '法学院',
        '医学院',
        '机械工程学院',
        '土木工程学院',
    ]


def register_view(request):
    if request.user.is_authenticated:
        return redirect('products:product_list')

    if request.method == 'POST':
        student_id = request.POST.get('student_id', '').strip()
        name = request.POST.get('name', '').strip()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '').strip()
        password2 = request.POST.get('password2', '').strip()

        errors = {}

        if not re.match(r'^\d{10,12}$', student_id):
            errors['student_id'] = '请输入正确的学号（10-12位数字）'
        elif User.objects.filter(student_id=student_id).exists():
            errors['student_id'] = '该学号已被注册'

        if not name or len(name) < 2 or len(name) > 20:
            errors['name'] = '请输入2-20位用户名'

        if not re.match(r'^1\d{10}$', phone):
            errors['phone'] = '手机号格式错误'

        if len(password) < 8:
            errors['password'] = '密码至少8位'
        elif not re.search(r'[A-Za-z]', password) or not re.search(r'\d', password):
            errors['password'] = '密码必须同时包含字母和数字'
        elif password != password2:
            errors['password2'] = '两次密码不一致'

        if errors:
            return render(request, 'users/register.html', {
                'errors': errors, 'data': request.POST,
            })

        user = User.objects.create_user(
            student_id=student_id, password=password,
            name=name, phone=phone,
        )
        messages.success(request, f'注册成功！欢迎 {user.name}，现在可以登录了。')
        return redirect('users:login')

    return render(request, 'users/register.html')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('products:product_list')

    if request.method == 'POST':
        student_id = request.POST.get('student_id', '').strip()
        password = request.POST.get('password', '').strip()

        if not student_id or not password:
            messages.error(request, '请输入学号和密码')
            return render(request, 'users/login.html')

        try:
            user = User.objects.get(student_id=student_id)
        except User.DoesNotExist:
            messages.error(request, '学号或密码错误')
            return render(request, 'users/login.html')

        if user.status == User.Status.FROZEN:
            messages.error(request, '账户已被冻结，请联系管理员')
            return render(request, 'users/login.html')

        if user.is_locked:
            remaining = (user.locked_until - timezone.now()).seconds // 60
            messages.error(request, f'账户已被锁定，请 {remaining} 分钟后再试')
            return render(request, 'users/login.html')

        auth_user = authenticate(request, student_id=student_id, password=password)

        if auth_user is not None:
            login(request, auth_user)
            user.reset_login_attempts()
            messages.success(request, f'欢迎回来，{user.name}！')
            next_url = request.GET.get('next', '')
            return redirect(next_url or 'products:product_list')
        else:
            user.record_failed_login()
            remaining = 5 - user.login_attempts
            if remaining > 0:
                messages.error(request, f'密码错误，还剩 {remaining} 次尝试机会')
            else:
                messages.error(request, '登录失败次数过多，账户已被锁定 15 分钟')
            return render(request, 'users/login.html')

    return render(request, 'users/login.html')


def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.success(request, '已安全退出')
    return redirect('products:product_list')


@login_required
def profile_view(request):
    user = request.user
    return render(request, 'users/profile.html', {
        'user': user,
        'buy_orders_count': user.buy_orders.count(),
        'sell_orders_count': user.sell_orders.count(),
        'products_count': user.products.count(),
        'received_reviews': user.received_reviews.all()[:5],
    })


@login_required
def verify_view(request):
    """Student identity verification with Luhn checksum"""
    user = request.user

    if user.is_verified:
        messages.info(request, '您已完成实名认证')
        return redirect('users:profile')

    if request.method == 'POST':
        real_name = request.POST.get('real_name', '').strip()
        id_card = request.POST.get('id_card', '').strip()
        college = request.POST.get('college', '').strip()
        agreed = request.POST.get('agreed') == 'on'

        errors = {}

        # Real name: 2-10 Chinese characters
        if not re.match(r'^[一-鿿]{2,10}$', real_name):
            errors['real_name'] = '请输入2-10位中文姓名'

        # ID card: 18-digit format + Luhn checksum
        if not re.match(r'^\d{17}[\dXx]$', id_card):
            errors['id_card'] = '身份证号格式不正确'
        elif not _check_id_card_luhn(id_card):
            errors['id_card'] = '身份证号校验不通过（请检查输入）'

        if not college:
            errors['college'] = '请选择所属学院'

        if not agreed:
            errors['agreed'] = '请勾选承诺'

        if errors:
            return render(request, 'users/verify.html', {
                'errors': errors,
                'data': request.POST,
                'colleges': _get_colleges(),
            })

        # Encrypt ID card before storing (simplified - use AES in production)
        user.real_name = real_name
        user.id_card = _simple_encrypt(id_card)
        user.college = college
        user.is_verified = True
        user.save(update_fields=['real_name', 'id_card', 'college', 'is_verified'])

        messages.success(request, '实名认证提交成功！您现在可以发布商品了。')
        return redirect('users:profile')

    return render(request, 'users/verify.html', {
        'colleges': _get_colleges(),
    })


# ── Simple encryption helper (replace with AES in production) ──
def _simple_encrypt(text):
    """Simple obfuscation - replace with proper AES-256 in production"""
    import base64
    if not text:
        return ''
    encoded = base64.b64encode(text.encode()).decode()
    return f'ENC:{encoded}'


def _simple_decrypt(text):
    """Reverse of _simple_encrypt"""
    import base64
    if not text or not text.startswith('ENC:'):
        return text
    try:
        return base64.b64decode(text[4:]).decode()
    except Exception:
        return text
