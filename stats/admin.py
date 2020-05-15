from django.contrib import admin

from .models import ProductView
from django.contrib.auth.models import User


class ProductViewAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        'date',
        'ip_address',
        'user',
        'tracking_id',
        'product',
    )
    list_filter = ('date', ) #'user')
    raw_id_fields = ('product',)
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'user':
            kwargs["queryset"] = User.objects.filter(is_staff = False)
                
        return super(ProductViewAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)
        
admin.site.register(ProductView, ProductViewAdmin)
