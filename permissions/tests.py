import json
from unittest.mock import patch
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from permissions.models import PermissionRule, Resource, Action

User = get_user_model()


def is_admin(user_id):
    try:
        user = User.objects.get(id=user_id, is_active=True)
        return user.email == "admin@example.com"
    except User.DoesNotExist:
        return False


class ManageRulesViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = '/api/permissions/rules/'

        # Создаём пользователей
        self.admin = User.objects.create_user(
            email='admin@example.com',
            password='admin123',
            first_name='Admin'
        )
        self.regular_user = User.objects.create_user(
            email='user@example.com',
            password='user123',
            first_name='User'
        )

        # Создаём ресурсы и действия
        self.project_resource = Resource.objects.create(name='Project', codename='project')
        self.document_resource = Resource.objects.create(name='Document', codename='document')

        self.read_action = Action.objects.create(name='Read', codename='read')
        self.create_action = Action.objects.create(name='Create', codename='create')

        # Создаём правило для теста
        self.rule = PermissionRule.objects.create(
            user=self.regular_user,
            resource=self.project_resource,
            action=self.read_action,
            is_allowed=True
        )

    @patch('permissions.views.is_admin')
    @patch('permissions.views.decode_jwt')
    def test_get_rules_as_admin(self, mock_decode_jwt, mock_is_admin):
        """Админ может получить список всех правил"""
        mock_decode_jwt.return_value = str(self.admin.id)
        mock_is_admin.return_value = True

        response = self.client.get(
            self.url,
            HTTP_AUTHORIZATION='Bearer fake.jwt.token'
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('rules', data)
        self.assertEqual(len(data['rules']), 1)

        rule_data = data['rules'][0]
        self.assertEqual(rule_data['user_email'], 'user@example.com')
        self.assertEqual(rule_data['resource'], 'project')
        self.assertEqual(rule_data['action'], 'read')
        self.assertTrue(rule_data['is_allowed'])

    @patch('permissions.views.is_admin')
    @patch('permissions.views.decode_jwt')
    def test_get_rules_forbidden_for_regular_user(self, mock_decode_jwt, mock_is_admin):
        """Обычный пользователь не может получить правила"""
        mock_decode_jwt.return_value = str(self.regular_user.id)
        mock_is_admin.return_value = False  # ← ключевой момент

        response = self.client.get(
            self.url,
            HTTP_AUTHORIZATION='Bearer fake.jwt.token'
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json(), {'error': 'Forbidden'})

    @patch('permissions.views.is_admin')
    @patch('permissions.views.decode_jwt')
    def test_create_rule_success(self, mock_decode_jwt, mock_is_admin):
        """Админ может создать новое правило"""
        mock_decode_jwt.return_value = str(self.admin.id)
        mock_is_admin.return_value = True

        payload = {
            'user_email': 'user@example.com',
            'resource': 'document',
            'action': 'create',
            'is_allowed': True
        }

        response = self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_AUTHORIZATION='Bearer fake.jwt.token'
        )

        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertIn('id', data)
        self.assertTrue(data['created'])

        # Проверяем, что правило создано
        self.assertTrue(PermissionRule.objects.filter(
            user=self.regular_user,
            resource=self.document_resource,
            action=self.create_action
        ).exists())

    @patch('permissions.views.is_admin')
    @patch('permissions.views.decode_jwt')
    def test_update_existing_rule(self, mock_decode_jwt, mock_is_admin):
        """Админ может обновить существующее правило"""
        mock_decode_jwt.return_value = str(self.admin.id)
        mock_is_admin.return_value = True

        payload = {
            'user_email': 'user@example.com',
            'resource': 'project',
            'action': 'read',
            'is_allowed': False  # меняем на False
        }

        response = self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_AUTHORIZATION='Bearer fake.jwt.token'
        )

        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertFalse(data['created'])  # правило обновлено, не создано

        # Проверяем обновление
        self.rule.refresh_from_db()
        self.assertFalse(self.rule.is_allowed)

    @patch('permissions.views.is_admin')
    @patch('permissions.views.decode_jwt')
    def test_create_rule_user_not_found(self, mock_decode_jwt, mock_is_admin):
        """Ошибка при несуществующем пользователе"""
        mock_decode_jwt.return_value = str(self.admin.id)
        mock_is_admin.return_value = True

        payload = {
            'user_email': 'nonexistent@example.com',
            'resource': 'project',
            'action': 'read'
        }

        response = self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_AUTHORIZATION='Bearer fake.jwt.token'
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('Object not found', response.json()['error'])


class DeleteRuleViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.delete_url = lambda rule_id: f'/api/permissions/rules/{rule_id}/'

        # Пользователи
        self.admin = User.objects.create_user(
            email='admin@example.com',
            password='admin123',
            first_name='Admin'
        )
        self.regular_user = User.objects.create_user(
            email='user@example.com',
            password='user123',
            first_name='User'
        )

        # Ресурсы и действия
        resource = Resource.objects.create(name='Project', codename='project')
        action = Action.objects.create(name='Read', codename='read')

        # Правило для удаления
        self.rule = PermissionRule.objects.create(
            user=self.regular_user,
            resource=resource,
            action=action,
            is_allowed=True
        )

    @patch('permissions.views.is_admin')
    @patch('permissions.views.decode_jwt')
    def test_delete_rule_success(self, mock_decode_jwt, mock_is_admin):
        """Админ успешно удаляет правило"""
        mock_decode_jwt.return_value = str(self.admin.id)
        mock_is_admin.return_value = True

        response = self.client.delete(
            self.delete_url(self.rule.id),
            HTTP_AUTHORIZATION='Bearer fake.jwt.token'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'message': 'Rule deleted'})

        # Проверяем, что правило удалено
        self.assertFalse(PermissionRule.objects.filter(id=self.rule.id).exists())

    @patch('permissions.views.is_admin')
    @patch('permissions.views.decode_jwt')
    def test_delete_nonexistent_rule(self, mock_decode_jwt, mock_is_admin):
        """Попытка удалить несуществующее правило"""
        mock_decode_jwt.return_value = str(self.admin.id)
        mock_is_admin.return_value = True

        response = self.client.delete(
            self.delete_url(999999),  # несуществующий ID
            HTTP_AUTHORIZATION='Bearer fake.jwt.token'
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {'error': 'Rule not found'})

    @patch('permissions.views.is_admin')
    @patch('permissions.views.decode_jwt')
    def test_delete_rule_forbidden_for_regular_user(self, mock_decode_jwt, mock_is_admin):
        """Обычный пользователь не может удалять правила"""
        mock_decode_jwt.return_value = str(self.regular_user.id)
        mock_is_admin.return_value = False

        response = self.client.delete(
            self.delete_url(self.rule.id),
            HTTP_AUTHORIZATION='Bearer fake.jwt.token'
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json(), {'error': 'Forbidden'})

        # Убеждаемся, что правило НЕ удалено
        self.assertTrue(PermissionRule.objects.filter(id=self.rule.id).exists())
