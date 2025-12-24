# Собственную систему аутентификации и авторизации.

Собственная система аутентификации и авторизации без использования "коробочных" решений Django/DRF.

## Возможности

- Регистрация, вход, обновление, мягкое удаление аккаунта
- JWT-токены
- Гибкая система прав: пользователь → ресурс → действие
- Только админ (`admin@example.com`) может управлять правами
- Mock-API: проекты с разными правами

## Запуск

1. Создайте виртуальное окружение:
    ```bash
    python -m venv venv
    source venv/bin/activate

2. Установите зависимости:
    ```bash
    pip install -r requirements.txt
   
3. Настройте .env (см. .env.example)

4. Примените миграции:
    ```bash
    python manage.py makemigrations
    python manage.py migrate
   
5. Создайте админа вручную через shell:
    ```bash
    python manage.py shell
    from users.models import User
    User.objects.create_user(email='admin@example.com', password='admin123', first_name='Admin', is_active=True)
   
6. Запустите сервер:
    ```bash
    python manage.py runserver