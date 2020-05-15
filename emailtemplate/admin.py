# -*- coding: utf-8 -*-
from django.contrib import admin

from .models import EmailTemplate


class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        'title',
        'description',
        'slug',
        'from_email',
        'to_email',
        'subject',
        'body',
    )
    search_fields = ('slug',)
admin.site.register(EmailTemplate, EmailTemplateAdmin)

