from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.contrib.auth.hashers import make_password


class UserManager(BaseUserManager):
    """ Класс сервисных операций с пользователями """

    def create_user(self, email, password=None, **extra_fields):
        """ Создание пользователя """
        if not email:
            raise ValueError('Email required')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.password = make_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """ Создание суперпользователя """
        extra_fields.setdefault('is_active', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser):
    """ Модель "Пользователь" """
    email = models.EmailField(unique=True, name='email')
    first_name = models.CharField(max_length=100, name='Имя')
    last_name = models.CharField(max_length=100, blank=True, name='Фамилия')
    patronymic = models.CharField(max_length=100, blank=True, name='Отчество')
    is_active = models.BooleanField(default=True, name='Активный')
    created_at = models.DateTimeField(auto_now_add=True, name='Когда создан')
    updated_at = models.DateTimeField(auto_now=True, name='Когда обновлен')


    object = UserManager()
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name']
