from django.contrib.auth.hashers import make_password
from django.http import JsonResponse
from django.contrib.auth import authenticate
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth import get_user_model
from core.auth import generate_jwt
import json

User = get_user_model()


@csrf_exempt
@require_http_methods(["POST"])
def register(request):
    data = json.loads(request.body)
    email = data.get('email')
    password = data.get('password')
    password2 = data.get('password2')
    first_name = data.get('first_name', '')
    last_name = data.get('last_name', '')
    patronymic = data.get('patronymic', '')

    if password != password2:
        return JsonResponse({'error': 'Passwords do not match'}, status=400)
    if User.objects.filter(email=email).exists():
        return JsonResponse({'error': 'Email already exists'}, status=400)

    user = User.objects.create_user(
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
        patronymic=patronymic
    )
    return JsonResponse({'message': 'User created'}, status=201)


@csrf_exempt
@require_http_methods(["POST"])
def login_view(request):
    data = json.loads(request.body)
    email = data.get('email')
    password = data.get('password')
    user = authenticate(request, username=email, password=password)
    if user and user.is_active:
        token = generate_jwt(user.id)
        return JsonResponse({'token': token})
    return JsonResponse({'error': 'Invalid credentials'}, status=401)


@csrf_exempt
@require_http_methods(["POST"])
def logout_view(request):
    return JsonResponse({'message': 'Logged out'})


@csrf_exempt
@require_http_methods(["PATCH"])
def update_profile(request):
    auth_header = request.META.get('HTTP_AUTHORIZATION')
    if not auth_header or not auth_header.startswith('Bearer '):
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    token = auth_header.split(' ')[1]
    from core.auth import decode_jwt
    try:
        user_id = decode_jwt(token)
        user = User.objects.get(id=user_id, is_active=True)
    except Exception:
        return JsonResponse({'error': 'Unauthorized'}, status=401)

    data = json.loads(request.body)
    for field in ['first_name', 'last_name', 'patronymic', 'email']:
        if field in data:
            setattr(user, field, data[field])
    if 'password' in data:
        user.password = make_password(data['password'])
    user.save()
    return JsonResponse({'message': 'Profile updated'})


@csrf_exempt
@require_http_methods(["DELETE"])
def delete_account(request):
    auth_header = request.META.get('HTTP_AUTHORIZATION')
    if not auth_header or not auth_header.startswith('Bearer '):
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    token = auth_header.split(' ')[1]
    from core.auth import decode_jwt
    try:
        user_id = decode_jwt(token)
        user = User.objects.get(id=user_id, is_active=True)
    except Exception:
        return JsonResponse({'error': 'Unauthorized'}, status=401)

    user.is_active = False
    user.save()
    return JsonResponse({'message': 'Account deactivated'})
