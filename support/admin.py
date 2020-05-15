from django.contrib import admin
from .models import Query, Conversation, HelpCategory, HelpTopic
from catalog.models import VendorAdminUser
from django.contrib.auth.models import User

from django import forms

class ConversationForm( forms.ModelForm ):
    body = forms.CharField( widget=forms.Textarea )
    class Meta:
        fields = '__all__'
        model = Conversation


class ConversationInlineAdmin(admin.StackedInline):
    model = Conversation
    form = ConversationForm
    
    readonly_fields = ('query',  'customer', )

    # def get_readonly_fields(self, request, obj=None):
    #     if obj:
    #         return self.readonly_fields + ('query', 'vendoradmin', 'customer', 'body',)
    #     return self.readonly_fields

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'customer':
                kwargs["queryset"] = User.objects.filter(is_staff = False)
                
        if db_field.name == 'vendoradmin':
            if not request.user.is_superuser:
                kwargs["queryset"] = User.objects.filter(
                    pk=request.user.id)
                
        return super(ConversationInlineAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

#TODO: list filter - limit orders and customers to vendor context
class QueryAdmin(admin.ModelAdmin):
    inlines = [ConversationInlineAdmin, ]
    list_display = (
        u'id',
        'created',
        'modified',
        'customer',
        'order',
        'subject',
        'status',
    )
    # list_filter = ('created', 'modified',) # 'customer', 'order')

    readonly_fields = ('customer', 'order', 'subject',) 

    def get_queryset(self, request):
        """Limit Pages to those that belong to the request's user."""

        qs = super(QueryAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs
        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(order__vendor=vendor_admin_user.vendor)
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'customer':
            kwargs["queryset"] = User.objects.filter(is_staff = False)
                
        return super(QueryAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)
        
admin.site.register(Query, QueryAdmin)


class HelpTopicAdmin(admin.ModelAdmin):
    list_display = ('id', 'view_or_read', 'popular_topic', 'question', )
    list_filter = ('view_or_read', 'popular_topic', )


class HelpTopicInline(admin.TabularInline):
    model = HelpTopic


class HelpCategoryAdmin(admin.ModelAdmin):
    inlines = [HelpTopicInline]
    list_display = ('id', 'category', 'parent', )
    list_filter = ('category', 'parent', )


admin.site.register(HelpTopic, HelpTopicAdmin)
admin.site.register(HelpCategory, HelpCategoryAdmin)
