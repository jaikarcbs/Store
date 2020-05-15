# -*- coding: utf-8 -*-
from django.contrib import admin

from .models import SearchTerm
from django.contrib.auth.models import User


class SearchTermAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        'q',
        'search_date',
        'ip_address',
        'tracking_id',
        'user',
    )
    list_filter = ('search_date', )  # 'user')

    list_select_related = ('user',)
    readonly_fields = (
        u'id',
        'q',
        'search_date',
        'ip_address',
        'tracking_id',
        'user',
    )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'user':
            kwargs["queryset"] = User.objects.filter(is_staff=False)

        return super(SearchTermAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

admin.site.register(SearchTerm, SearchTermAdmin)
