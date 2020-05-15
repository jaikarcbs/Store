from django.contrib.auth.models import User
from django.db import models


class SearchTerm(models.Model):
    q = models.CharField(max_length=50)
    search_date = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField()
    tracking_id = models.CharField(max_length=50, default='')
    user = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)

    def __str__(self):
        return self.q

# class ProductIndex(indexes.SearchIndex, indexes.Indexable):
#     # text = indexes.CharField(document=True, use_template=True)
#     # author = indexes.CharField(model_attr='user')
#     # pub_date = indexes.DateTimeField(model_attr='pub_date')

#     text = indexes.CharField(document=True, use_template=True)
#     title = indexes.CharField(model_attr='title')
#     description = indexes.CharField(model_attr='description')
#     slug = indexes.CharField(model_attr='slug')
#     manufacturer = indexes.CharField(model_attr='manufacturer')
#     brand = indexes.CharField(model_attr='brand')
#     sku = indexes.CharField(model_attr='sku')
#     is_active = indexes.BooleanField(model_attr='is_active')
#     detail_description = indexes.CharField(model_attr='detail_description')
#     meta_keywords = indexes.CharField(model_attr='meta_keywords')
#     meta_description = indexes.CharField(model_attr='meta_description')
#     # categories = indexes.CharField(model_attr='categories')
#     # tax_class = indexes.CharField(model_attr='tax_class')
#     technical_sheet_filepath = indexes.CharField(model_attr='technical_sheet_filepath')
#     brochure_url = indexes.CharField(model_attr='brochure_url')
#     directions_for_use_url = indexes.CharField(model_attr='directions_for_use_url')
#     is_base_product = indexes.BooleanField(model_attr='is_base_product')
#     is_a_product_variant = indexes.BooleanField(model_attr='is_a_product_variant')
#     # base_product = indexes.CharField(model_attr='base_product')
#     created = indexes.DateTimeField(model_attr='created')
#     modified = indexes.DateTimeField(model_attr='modified')

#     def get_model(self):
#         return Product

#     def index_queryset(self, using=None):
#         """Used when the entire index for model is updated."""
#         return self.get_model().objects.filter(modified__lte=timzone.now())
