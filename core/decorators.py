from functools import wraps
from django.http import JsonResponse
from django.core.exceptions import ObjectDoesNotExist
from core.auth import decode_jwt
from users.models import User
from permissions.models import PermissionRule

def require_permission(resource_codename, action_codename):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            auth_header = request.META.get('HTTP_AUTHORIZATION')
            if not auth_header or not auth_header.startswith('Bearer '):
                return JsonResponse({'error': 'Unauthorized'}, status=401)

            token = auth_header.split(' ')[1]
            try:
                user_id = decode_jwt(token)
                user = User.objects.get(id=user_id, is_active=True)
            except (ValueError, ObjectDoesNotExist):
                return JsonResponse({'error': 'Unauthorized'}, status=401)

            has_perm = PermissionRule.objects.filter(
                user=user,
                resource__codename=resource_codename,
                action__codename=action_codename,
                is_allowed=True
            ).exists()

            if not has_perm:
                return JsonResponse({'error': 'Forbidden'}, status=403)

            request.user = user
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator