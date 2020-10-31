# -*- coding: utf-8 -*-
from django.contrib import admin

from .models import CompanyProfile, JumbotronImage, Quote, SeoCategory, SeoCategoryItem
from django import forms
from catalog.models import Category,Brand
from django.conf import settings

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

class CategoryChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        if obj.vendor:
            return "{} - {}".format(obj.name,obj.vendor)
        else:
            return "{}".format(obj.name)

class BrandChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        if obj.vendor:
            return "{} - {}".format(obj.title,obj.vendor)
        else:
            return "{}".format(obj.title)

class SeoCategoryItemInline(admin.TabularInline):
    '''
    Tabular Inline View for SeoCategoryItem
    '''

    model = SeoCategoryItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = (,)
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if settings.ECOMM_COUNTRY == "UK":
            if db_field.name == 'category':
                return CategoryChoiceField(queryset=Category.objects.all(),required=False)

            if db_field.name == 'brand':
                return BrandChoiceField(queryset=Brand.objects.all(),required=False)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class SeoCategoryAdmin(admin.ModelAdmin):
    inlines = [SeoCategoryItemInline, ]
    list_display = (
        'title',
        'is_active',
    )
    list_filter = ('title', 'is_active',)

admin.site.register(SeoCategory, SeoCategoryAdmin)
