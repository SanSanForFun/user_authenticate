from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.exceptions import ObjectDoesNotExist
import json
from core.auth import decode_jwt
from users.models import User
from .models import PermissionRule, Resource, Action


def is_admin(user_id):
    try:
        user = User.objects.get(id=user_id, is_active=True)
        # Простая проверка: админ — пользователь с email=admin@example.com
        return user.email == "admin@example.com"
    except User.DoesNotExist:
        return False


@csrf_exempt
@require_http_methods(["GET", "POST"])
def manage_rules(request):
    auth_header = request.META.get('HTTP_AUTHORIZATION')
    if not auth_header or not auth_header.startswith('Bearer '):
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    token = auth_header.split(' ')[1]
    try:
        user_id = decode_jwt(token)
        if not is_admin(user_id):
            return JsonResponse({'error': 'Forbidden'}, status=403)
    except Exception:
        return JsonResponse({'error': 'Unauthorized'}, status=401)

    if request.method == "GET":
        rules = []
        for rule in PermissionRule.objects.select_related('user', 'resource', 'action'):
            rules.append({
                'id': rule.id,
                'user_email': rule.user.email,
                'resource': rule.resource.codename,
                'action': rule.action.codename,
                'is_allowed': rule.is_allowed
            })
        return JsonResponse({'rules': rules})

    if request.method == "POST":
        data = json.loads(request.body)
        try:
            user = User.objects.get(email=data['user_email'])
            resource = Resource.objects.get(codename=data['resource'])
            action = Action.objects.get(codename=data['action'])
            rule, created = PermissionRule.objects.update_or_create(
                user=user,
                resource=resource,
                action=action,
                defaults={'is_allowed': data.get('is_allowed', True)}
            )
            return JsonResponse({'id': rule.id, 'created': created}, status=201)
        except ObjectDoesNotExist as e:
            return JsonResponse({'error': f'Object not found: {str(e)}'}, status=400)


@csrf_exempt
@require_http_methods(["DELETE"])
def delete_rule(request, rule_id):
    auth_header = request.META.get('HTTP_AUTHORIZATION')
    if not auth_header or not auth_header.startswith('Bearer '):
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    token = auth_header.split(' ')[1]
    try:
        user_id = decode_jwt(token)
        if not is_admin(user_id):
            return JsonResponse({'error': 'Forbidden'}, status=403)
    except Exception:
        return JsonResponse({'error': 'Unauthorized'}, status=401)

    try:
        rule = PermissionRule.objects.get(id=rule_id)
        rule.delete()
        return JsonResponse({'message': 'Rule deleted'})
    except PermissionRule.DoesNotExist:
        return JsonResponse({'error': 'Rule not found'}, status=404)
