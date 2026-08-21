from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class Notification(models.Model):
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    url = models.URLField(blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} -> {self.recipient.username}"


def create_notification(recipient, title, message, url='', *, is_read=False):
    if recipient is None:
        return None

    if isinstance(recipient, (list, tuple, set)):
        created = []
        for user in recipient:
            obj = create_notification(user, title, message, url, is_read=is_read)
            if obj is not None:
                created.append(obj)
        return created

    if hasattr(recipient, 'all'):
        created = []
        for user in recipient.all():
            obj = create_notification(user, title, message, url, is_read=is_read)
            if obj is not None:
                created.append(obj)
        return created

    if not isinstance(recipient, User):
        return None

    return Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        url=url or '',
        is_read=is_read,
    )


def notify_admins(title, message, url=''):
    admins = User.objects.filter(is_staff=True, is_active=True).distinct()
    return create_notification(admins, title, message, url)
