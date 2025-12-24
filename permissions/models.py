from django.db import models
from users.models import User

class Resource(models.Model):
    name = models.CharField(max_length=100)
    codename = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name

class Action(models.Model):
    name = models.CharField(max_length=50)
    codename = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name

class PermissionRule(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE)
    action = models.ForeignKey(Action, on_delete=models.CASCADE)
    is_allowed = models.BooleanField(default=True)

    class Meta:
        unique_together = ('user', 'resource', 'action')