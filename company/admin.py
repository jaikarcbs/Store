# -*- coding: utf-8 -*-
from django.contrib import admin

from .models import CompanyProfile, JumbotronImage, Quote, SeoCategory, SeoCategoryItem
from django import forms


class JumbotronImageInline(admin.TabularInline):
    model = JumbotronImage
    min_num = 0
    max_num = 5
    extra = 1


class QuoteInline(admin.TabularInline):
    model = Quote
    min_num = 0
    max_num = 5
    extra = 1



class CompanyProfileForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(CompanyProfileForm, self).__init__(*args, **kwargs)
        self.fields['about_us'].widget = admin.widgets.AdminTextareaWidget()

   

class CompanyProfileAdmin(admin.ModelAdmin):
    form = CompanyProfileForm

    inlines = [QuoteInline, JumbotronImageInline, ]
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'email',
        'logo',
        'phone_1',
        'phone_2',
        'phone_3',
        'fax',
        'address_1',
        'address_2',
        'city',
        'state',
        'country',
        'zip',
        'about_us',
        'facebook_url',
        'twitter_url',
        'linkedin_url',
        'instagram_url',
        'pinterest_url',
        'time_interval_in_secs',
    )
    # list_filter = ('created', 'modified')
admin.site.register(CompanyProfile, CompanyProfileAdmin)


class SeoCategoryItemInline(admin.TabularInline):
    '''
    Tabular Inline View for SeoCategoryItem
    '''
    model = SeoCategoryItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = (,)


class SeoCategoryAdmin(admin.ModelAdmin):
    inlines = [SeoCategoryItemInline, ]
    list_display = (
        'title',
        'is_active',
    )
    list_filter = ('title', 'is_active',)

admin.site.register(SeoCategory, SeoCategoryAdmin)
