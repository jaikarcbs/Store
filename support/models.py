from django.db import models, IntegrityError
from django.utils.crypto import get_random_string
from mptt.fields import TreeForeignKey
from mptt.models import MPTTModel
from checkout.models import Order
from django.contrib.auth.models import User
from accounts.models import UserProfile
from django_extensions.db.models import TimeStampedModel


class Query(TimeStampedModel):

    OPEN = 1
    CLOSED = 2
    CANCELLED = 3
    QUERY_STATUSES = (
        (OPEN, 'Open'), (CLOSED, 'Closed'), (CANCELLED, 'Cancelled'),)

    customer = models.ForeignKey(User, on_delete=models.CASCADE)
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    subject = models.CharField(max_length=255, blank=True, null=True)
    # body = models.CharField(max_length=255)
    # created_date = models.DateTimeField(auto_now_add=True)
    status = models.PositiveSmallIntegerField(choices=QUERY_STATUSES)

    class Meta:
        verbose_name = "Query"
        verbose_name_plural = "Querys"

    #@models.permalink
    def get_absolute_url(self):
        return ('query_partial', (), {'query_id': self.id})

    def __str__(self):
        return "%s - %s -%s" % (self.customer, self.subject, self.get_status_display())


class Conversation(TimeStampedModel):

    query = models.ForeignKey(Query, on_delete=models.CASCADE)
    vendoradmin = models.ForeignKey(
        User, blank=True, null=True, related_name='+', on_delete=models.SET_NULL)
    customer = models.ForeignKey(User, blank=True, null=True, related_name='+', on_delete=models.CASCADE)
    body = models.CharField(max_length=1024)
    # created_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Conversation"
        verbose_name_plural = "Conversations"

    def __str__(self):
        return "%s - %s - %s" % (self.customer, self.vendoradmin, self.body)


class HelpCategory(MPTTModel, models.Model):
    category = models.CharField(max_length=256)
    parent = TreeForeignKey('self', blank=True, null=True, db_index=True, related_name='children', on_delete=models.CASCADE)

    class MPTTMeta:
        def __init__(self):
            pass

        order_insertion_by = ['category']

    class Meta:
        verbose_name = "HelpCategory"
        verbose_name_plural = "HelpCategories"

    def __str__(self):
        return self.category


class HelpTopic(models.Model):
    category = models.ForeignKey(HelpCategory, related_name='tracks', on_delete=models.PROTECT)
    view_or_read = models.IntegerField(default=0, editable=False)
    popular_topic = models.BooleanField(default=False, help_text="Recommended for customer to learn.")
    question = models.CharField(max_length=1024)
    answer = models.TextField(max_length=4096)

    class Meta:
        verbose_name = "HelpTopic"
        verbose_name_plural = "HelpTopics"

    def __str__(self):
        return self.question
