from django.contrib import admin
from dal import autocomplete
from . import models
# Register your models here.


admin.site.register(models.Product)
admin.site.register(models.Brand)
admin.site.register(models.Category)
admin.site.register(models.ProductAttribute)
admin.site.register(models.ProductCategories)
admin.site.register(models.ProductVariationAttribute)
