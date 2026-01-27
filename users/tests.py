from django.test import TestCase, Client
from django.contrib.auth import get_user_model
import json
from unittest.mock import patch

User = get_user_model()


class RegisterViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.register_url = '/api/auth/register/'

    def test_register_success(self):
        """Успешная регистрация нового пользователя"""
        payload = {
            'email': 'test@example.com',
            'password': 'secure123',
            'password2': 'secure123',
            'first_name': 'John',
            'last_name': 'Doe',
            'patronymic': 'Ivanovich'
        }

        response = self.client.post(
            self.register_url,
            data=json.dumps(payload),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(User.objects.count(), 1)
        user = User.objects.get(email='test@example.com')
        self.assertEqual(user.first_name, 'John')
        self.assertTrue(user.check_password('secure123'))
        self.assertTrue(user.is_active)

        # Проверяем ответ
        self.assertEqual(response.json(), {'message': 'User created'})

    def test_register_password_mismatch(self):
        """Пароли не совпадают"""
        payload = {
            'email': 'test2@example.com',
            'password': 'pass1',
            'password2': 'pass2',  # разные
            'first_name': 'Jane'
        }

        response = self.client.post(
            self.register_url,
            data=json.dumps(payload),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {'error': 'Passwords do not match'})
        self.assertEqual(User.objects.count(), 0)

    def test_register_email_already_exists(self):
        """Email уже зарегистрирован"""
        # Создаём пользователя
        User.objects.create_user(
            email='existing@example.com',
            password='oldpass123',
            first_name='Old'
        )

        payload = {
            'email': 'existing@example.com',
            'password': 'newpass123',
            'password2': 'newpass123',
            'first_name': 'New'
        }

        response = self.client.post(
            self.register_url,
            data=json.dumps(payload),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {'error': 'Email already exists'})
        self.assertEqual(User.objects.count(), 1)


class LoginViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.login_url = '/api/auth/login/'

        # Создаём пользователя
        self.user = User.objects.create_user(
            email='active@example.com',
            password='correct_password',
            first_name='Active'
        )

    @patch('users.views.generate_jwt')
    def test_login_success(self, mock_generate_jwt):
        """Успешный вход: возвращается токен"""
        mock_generate_jwt.return_value = 'fake-jwt-token'

        payload = {
            'email': 'active@example.com',
            'password': 'correct_password'
        }

        response = self.client.post(
            self.login_url,
            data=json.dumps(payload),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'token': 'fake-jwt-token'})
        mock_generate_jwt.assert_called_once_with(str(self.user.id))

    def test_login_wrong_password(self):
        """Неверный пароль"""
        payload = {
            'email': 'active@example.com',
            'password': 'wrong_password'
        }

        response = self.client.post(
            self.login_url,
            data=json.dumps(payload),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {'error': 'Invalid credentials'})


class UpdateProfileViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.update_url = '/api/users/me/'

        # Создаём пользователя
        self.user = User.objects.create_user(
            email='old@example.com',
            password='oldpass123',
            first_name='OldFirst',
            last_name='OldLast',
            patronymic='OldPatr'
        )

        # Генерируем валидный токен (mock)
        self.valid_token = 'valid.jwt.token'

    @patch('users.views.decode_jwt')
    def test_update_profile_success(self, mock_decode_jwt):
        """Успешное обновление профиля"""
        mock_decode_jwt.return_value = str(self.user.id)

        headers = {'HTTP_AUTHORIZATION': f'Bearer {self.valid_token}'}
        payload = {
            'first_name': 'NewFirst',
            'last_name': 'NewLast',
            'patronymic': 'NewPatr',
            'email': 'new@example.com'
        }

        response = self.client.patch(
            self.update_url,
            data=json.dumps(payload),
            content_type='application/json',
            **headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'message': 'Profile updated'})

        # Обновляем данные из БД
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'NewFirst')
        self.assertEqual(self.user.last_name, 'NewLast')
        self.assertEqual(self.user.patronymic, 'NewPatr')
        self.assertEqual(self.user.email, 'new@example.com')

    @patch('users.views.decode_jwt')
    def test_update_profile_user_not_found(self, mock_decode_jwt):
        """Пользователь не найден по user_id"""
        mock_decode_jwt.return_value = '999999'  # несуществующий ID

        response = self.client.patch(
            self.update_url,
            data=json.dumps({'first_name': 'Hacker'}),
            content_type='application/json',
            HTTP_AUTHORIZATION='Bearer fake.token'
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {'error': 'Unauthorized'})


class DeleteAccountViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.delete_url = '/api/users/me/'

        # Активный пользователь
        self.active_user = User.objects.create_user(
            email='active@example.com',
            password='pass123',
            first_name='Active'
        )

    @patch('users.views.decode_jwt')
    def test_delete_account_success(self, mock_decode_jwt):
        """Успешное мягкое удаление аккаунта"""
        mock_decode_jwt.return_value = str(self.active_user.id)

        headers = {'HTTP_AUTHORIZATION': 'Bearer valid.jwt.token'}
        response = self.client.delete(self.delete_url, **headers)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'message': 'Account deactivated'})

        # Проверяем, что пользователь деактивирован
        self.active_user.refresh_from_db()
        self.assertFalse(self.active_user.is_active)

    @patch('users.views.decode_jwt')
    def test_delete_account_user_not_found(self, mock_decode_jwt):
        """Пользователь не найден по user_id"""
        mock_decode_jwt.return_value = '999999'  # несуществующий ID

        response = self.client.delete(
            self.delete_url,
            HTTP_AUTHORIZATION='Bearer fake.token'
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {'error': 'Unauthorized'})
