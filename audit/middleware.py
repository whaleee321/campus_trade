"""
Audit log middleware - logs view-level actions automatically.
"""
from .models import AuditLog


class AuditLogMiddleware:
    """Middleware to log key operations to the audit log table."""

    MODULE_MAP = {
        'users': '用户服务',
        'products': '商品服务',
        'cart': '购物车服务',
        'orders': '订单服务',
        'reviews': '评价服务',
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # Only log POST actions for authenticated users on key routes
        if request.method == 'POST' and request.user.is_authenticated:
            path = request.path
            for prefix, module_name in self.MODULE_MAP.items():
                if f'/{prefix}/' in path:
                    action = self._describe_action(path, request)
                    if action:
                        AuditLog.objects.create(
                            user=request.user,
                            module=module_name,
                            action=action,
                            ip_address=self._get_ip(request),
                        )
                    break

        return response

    def _describe_action(self, path, request):
        """Map URL path to a human-readable action"""
        path_lower = path.lower()
        action_map = {
            'register': '用户注册',
            'login': '用户登录',
            'logout': '用户登出',
            'verify': '实名认证',
            'create': '发布商品',
            'off': '下架商品',
            'edit': '编辑',
            'review/': '审核',
            'add': '加入购物车',
            'remove': '移除购物车',
            'update': '更新',
            'status': '更新状态',
            'cancel': '取消订单',
        }
        for key, desc in action_map.items():
            if key in path_lower:
                return desc
        return 'POST操作'

    def _get_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '')
