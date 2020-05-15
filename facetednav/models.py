
from django.db import models
from catalog.models import Vendor
from django_extensions.db.models import TimeStampedModel

# Create your models here.
import uuid


class CategorySummary(TimeStampedModel):
    # TODO: Define fields here

    key = models.UUIDField(primary_key=True)

    category_slug = models.SlugField(blank=True, null=True)
    product_count = models.PositiveIntegerField(blank=True, null=True)
    vendor = models.ForeignKey(Vendor, related_name='category_summaries', blank=True, null=True, on_delete=models.CASCADE)
    product_ids = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ('vendor', 'category_slug',)
        verbose_name = "CategorySummary"
        verbose_name_plural = "CategorySummarys"

        # indexes = [models.Index(fields=['vendor', 'category_slug']), ]

    def __str__(self):
        return "%s-%s" % (self.vendor_id, self.category_slug)

    def save(self, **kwargs):
        if not self.key:
            self.key = uuid.uuid1()
        super(CategorySummary, self).save(**kwargs)


class ProductAttributeSummary(TimeStampedModel):
    # TODO: Define fields here
    key = models.UUIDField(primary_key=True)

    attribute_slug = models.SlugField(blank=True, null=True)
    attribute_value = models.CharField(max_length=255, blank=True, null=True)
    attribute_value_slug = models.SlugField(max_length=255, blank=True, null=True)
    vendor = models.ForeignKey(Vendor, related_name='product_attr_summaries', blank=True, null=True, on_delete=models.CASCADE)
    product_count = models.PositiveIntegerField(default=0)
    product_ids = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ('vendor', 'attribute_slug', 'attribute_value_slug', )
        verbose_name = "ProductAttributeSummary"
        verbose_name_plural = "ProductAttributeSummarys"

    def __str__(self):
        return "%s-%s-%s" % (self.vendor_id, self.attribute_slug, self.attribute_value_slug)

    def save(self, **kwargs):
        if not self.key:
            self.key = uuid.uuid1()
        super(CategorySummary, self).save(**kwargs)


SYNC_SUMMARY_STATUS = (
    ('in_progress', 'In Progress'),
    ('failed', 'Failed'),
    ('completed', 'Completed'),
    # ('',''),
    # ('',''),
)


class SyncSummary(TimeStampedModel):

    message = models.TextField(blank=True, null=True)
    status = models.CharField(choices=SYNC_SUMMARY_STATUS, max_length=15, default='in_progress', blank=True, null=True)

    class Meta:
        verbose_name = "SyncSummary"
        verbose_name_plural = "SyncSummarys"

class SolrUpdateIndex(TimeStampedModel):

    message = models.TextField(blank=True, null=True)
    status = models.CharField(choices=SYNC_SUMMARY_STATUS, max_length=15, default='in_progress', blank=True, null=True)

    class Meta:
        verbose_name = "SolrUpdateIndex"
        verbose_name_plural = "SolrUpdateIndexs"
