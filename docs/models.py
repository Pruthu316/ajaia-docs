import uuid
from django.contrib.auth.models import User
from django.db import models


class Document(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="owned")
    shared_with = models.ManyToManyField(User, blank=True, related_name="shared")
    title = models.CharField(max_length=120, default="Untitled document")
    content = models.TextField(blank=True, default="")
    version = models.PositiveIntegerField(default=1)
    updated = models.DateTimeField(auto_now=True)
    is_public = models.BooleanField(default=False)
    share_token = models.UUIDField(null=True, blank=True, unique=True)
    public_url = models.URLField(blank=True, default="")
    telegraph_path = models.CharField(max_length=255, blank=True, default="")
    telegraph_token = models.CharField(max_length=128, blank=True, default="")

    def __str__(self):
        return self.title