from dal import autocomplete
from django.conf import settings
from django.conf.urls import url
from django.contrib.admin.options import IS_POPUP_VAR
from django.contrib.admin.utils import unquote
from django.contrib.auth import update_session_auth_hash
from django.core.exceptions import PermissionDenied
from django.db import transaction, router
from django.http import Http404, HttpResponseRedirect
from django.contrib import admin, messages
from django import forms
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.encoding import force_text
from django.utils.html import escape
from django.utils.translation import ugettext, ugettext_lazy as _
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters

from myutils.views import user_profile_export_as_csv_action

from .models import UserProfile, UserPreferredVendor, CustomerSummary, RegisteredYearCode, CustomerCategory, \
    PlatinumCustomerConfig, CustomerCategoryRewardPointPercentage, RewardPointPercentage,CustomerCartDesc, CustomerCart, CustomerCartItem, CustomerCategoryPricing, EmailSubscriber, CustomerCategoryRewardPoint

from .models import UserProfile,UserAddress, UserPreferredVendor, CustomerSummary, RegisteredYearCode, CustomerCategory, \
    PlatinumCustomerConfig, CustomerCartDesc, CustomerCart, CustomerCartItem, CustomerCategoryPricing, EmailSubscriber, SmsConfigParam, SmsConfig

from checkout.models import OrderReturn, OrderReturnItem, ReturnProductStockRecord

from catalog.models import VendorAdminUser, Vendor
from django.contrib.auth.models import User
from catalog.admin import AdminFormNonSuperUserSavePermissionDeniedMixin, AdminFormWithRequestMixin, NonSuperUserSavePermissionDeniedAdminMixin


from django.contrib.admin.forms import AdminAuthenticationForm, AdminPasswordChangeForm
from django.contrib.admin.sites import AdminSite

from django.contrib.auth.forms import AuthenticationForm, UserChangeForm, UserCreationForm

from checkout.models import Order

from ajax_select import make_ajax_form
from ajax_select.admin import AjaxSelectAdmin

csrf_protect_m = method_decorator(csrf_protect)
sensitive_post_parameters_m = method_decorator(sensitive_post_parameters())


class StaffUsersNotAllowedAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        if user.is_staff:
            raise forms.ValidationError("Staff user not allowed on this site !")

        super(StaffUsersNotAllowedAuthenticationForm, self).confirm_login_allowed(user)

# override admin login  *****************
# ensure vendor is approved for the vendor admin to login
# else throw him out


class CustomAdminAuthForm(AdminAuthenticationForm):

    def clean(self):
        username = self.cleaned_data.get('username')

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise forms.ValidationError("Invalid Credentials !")

        if not user.is_superuser:
            try:
                vendor_admin_user = VendorAdminUser.objects.select_related().get(user__username=username)

            except VendorAdminUser.DoesNotExist:
                raise forms.ValidationError("Invalid Credentials !")

            if vendor_admin_user.vendor.status != 'approved':
                raise forms.ValidationError("This vendor is still not approved !")

        return super(CustomAdminAuthForm, self).clean()


AdminSite.login_form = CustomAdminAuthForm
# ************************************


class UserPreferredVendorInline(admin.TabularInline):
    model = UserPreferredVendor
    extra = 0


# TODO: having vendor foreignkey might not be correct way to find out vendor's customer.
# we may have to look thru the orders as well.
# looks like vendor field is not getting updated ??? have to fix this
class UserProfileAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = '__all__'

    def clean(self):
        cleaned_data = super(UserProfileAdminForm, self).clean()
        is_doctor = self.cleaned_data['is_doctor']
        doctor_registration_no = self.cleaned_data['doctor_registration_no']
        customer_cat = self.cleaned_data['customer_cat']
        if is_doctor and not doctor_registration_no:
            self.add_error('doctor_registration_no', 'doctor registration number is mandatory for doctor')
        if not is_doctor and customer_cat:
            self.add_error('customer_cat', 'Customer category can not assign to customer without doctor id ')
        return self.cleaned_data
      

class UserProfileAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = UserProfileAdminForm
    inlines = [UserPreferredVendorInline, ]

    list_display = (
        u'id',
        'user',
        'created',
        'modified',
        'registered_year_code',
        'city_soundex_code',
        'nth_customer_in_city',
        'city',
        'email',
        'phone',
        'is_doctor',
        'doctor_registration_no',
        'shipping_name',
        'shipping_address_1',
        'shipping_address_2',
        'shipping_city',
        'shipping_city2',
        'shipping_state',
        'shipping_country',
        'shipping_zip',
        'billing_name',
        'billing_address_1',
        'billing_address_2',
        'billing_city',
        'billing_city2',
        'billing_state',
        'billing_country',
        'billing_zip',
        # 'vendor',
    )

    search_fields = ('user__username', 'user__first_name', 'user__last_name')

    list_select_related = ('city', 'city__state', 'shipping_city', 'shipping_state',
                           'billing_city', 'billing_state',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
    # we may have to given superuser a way to view userprofile's auth user
    # vendors need not see this info****
    exclude = ('user',)


    actions = [user_profile_export_as_csv_action('Export selected User Profiles as CSV')]

    def get_actions(self, request):
        actions = super(UserProfileAdmin, self).get_actions(request)

        if not request.user.is_superuser:
            if 'Export selected User Profiles as CSV' in actions:
                del actions['Export selected User Profiles as CSV']
        return actions

    def get_queryset(self, request):
        """Limit to current vendor's customers."""

        qs = super(UserProfileAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)

        customers = Order.objects.filter(vendor_id=vendor_admin_user.vendor_id).values_list('user', flat=True).distinct()

        # print customers
        # vendor_customers=UserPreferredVendor.objects.filter(vendor=vendor_admin_user.vendor)
        # customer_ids = [cust.user_profile_id for cust in vendor_customers]
        # return qs.select_related().filter(id__in = customer_ids)
        # customers =[]
        return qs.select_related().filter(user_id__in=customers)

    # def formfield_for_foreignkey(self, db_field, request, **kwargs):
    #     """Limit choices to only your vendor."""

    #     # if db_field.name == 'vendor':
    #     #     if not request.user.is_superuser:
    #     #         vendor_admin_user = VendorAdminUser.objects.get(
    #     #             user=request.user)
    #     #         kwargs["queryset"] = Vendor.objects.filter(
    #     #             pk=vendor_admin_user.vendor.id)

    #     if db_field.name == 'user':
    #             kwargs["queryset"] = User.objects.filter(is_staff = False)

    #     return super(UserProfileAdmin, self).formfield_for_foreignkey(
    #         db_field, request, **kwargs)


admin.site.register(UserProfile, UserProfileAdmin)


class UserProxy(User):
    class Meta:
        proxy = True


class UserProfileInlines(admin.StackedInline):
    model = UserProfile
    extra = 0


class UserProfileCombinedAdmin(admin.ModelAdmin):
    inlines = [UserProfileInlines]

    add_form_template = 'admin/auth/user/add_form.html'
    change_user_password_template = None
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('Personal info'), {'fields': ('first_name', 'last_name', 'email')}),
        (_('Permissions'), {'fields': ('is_active', 'is_staff', 'is_superuser',
                                       'groups', 'user_permissions')}),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'password1', 'password2'),
        }),
    )
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'groups')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'userprofile__phone', 'userprofile__city__name')
    ordering = ('username',)
    filter_horizontal = ('groups', 'user_permissions',)

    def get_fieldsets(self, request, obj=None):
        if not obj:
            return self.add_fieldsets
        return super(UserProfileCombinedAdmin, self).get_fieldsets(request, obj)

    def get_form(self, request, obj=None, **kwargs):
        """
        Use special form during user creation
        """
        defaults = {}
        if obj is None:
            defaults['form'] = self.add_form
        defaults.update(kwargs)
        return super(UserProfileCombinedAdmin, self).get_form(request, obj, **defaults)

    def get_urls(self):
        return [
            url(
                r'^(.+)/password/$',
                self.admin_site.admin_view(self.user_change_password),
                name='auth_user_password_change',
            ),
        ] + super(UserProfileCombinedAdmin, self).get_urls()

    def lookup_allowed(self, lookup, value):
        # See #20078: we don't want to allow any lookups involving passwords.
        if lookup.startswith('password'):
            return False
        return super(UserProfileCombinedAdmin, self).lookup_allowed(lookup, value)

    @sensitive_post_parameters_m
    @csrf_protect_m
    def add_view(self, request, form_url='', extra_context=None):
        with transaction.atomic(using=router.db_for_write(self.model)):
            return self._add_view(request, form_url, extra_context)

    def _add_view(self, request, form_url='', extra_context=None):
        # It's an error for a user to have add permission but NOT change
        # permission for users. If we allowed such users to add users, they
        # could create superusers, which would mean they would essentially have
        # the permission to change users. To avoid the problem entirely, we
        # disallow users from adding users if they don't have change
        # permission.
        if not self.has_change_permission(request):
            if self.has_add_permission(request) and settings.DEBUG:
                # Raise Http404 in debug mode so that the user gets a helpful
                # error message.
                raise Http404(
                    'Your user does not have the "Change user" permission. In '
                    'order to add users, Django requires that your user '
                    'account have both the "Add user" and "Change user" '
                    'permissions set.')
            raise PermissionDenied
        if extra_context is None:
            extra_context = {}
        username_field = self.model._meta.get_field(self.model.USERNAME_FIELD)
        defaults = {
            'auto_populated_fields': (),
            'username_help_text': username_field.help_text,
        }
        extra_context.update(defaults)
        return super(UserProfileCombinedAdmin, self).add_view(request, form_url,
                                                              extra_context)

    @sensitive_post_parameters_m
    def user_change_password(self, request, id, form_url=''):
        if not self.has_change_permission(request):
            raise PermissionDenied
        user = self.get_object(request, unquote(id))
        if user is None:
            raise Http404(_('%(name)s object with primary key %(key)r does not exist.') % {
                'name': force_text(self.model._meta.verbose_name),
                'key': escape(id),
            })
        if request.method == 'POST':
            form = self.change_password_form(user, request.POST)
            if form.is_valid():
                form.save()
                change_message = self.construct_change_message(request, form, None)
                self.log_change(request, user, change_message)
                msg = ugettext('Password changed successfully.')
                messages.success(request, msg)
                update_session_auth_hash(request, form.user)
                return HttpResponseRedirect(
                    reverse(
                        '%s:%s_%s_change' % (
                            self.admin_site.name,
                            user._meta.app_label,
                            user._meta.model_name,
                        ),
                        args=(user.pk,),
                    )
                )
        else:
            form = self.change_password_form(user)

        fieldsets = [(None, {'fields': list(form.base_fields)})]
        adminForm = admin.helpers.AdminForm(form, fieldsets, {})

        context = {
            'title': _('Change password: %s') % escape(user.get_username()),
            'adminForm': adminForm,
            'form_url': form_url,
            'form': form,
            'is_popup': (IS_POPUP_VAR in request.POST or
                         IS_POPUP_VAR in request.GET),
            'add': True,
            'change': False,
            'has_delete_permission': False,
            'has_change_permission': True,
            'has_absolute_url': False,
            'opts': self.model._meta,
            'original': user,
            'save_as': False,
            'show_save': True,
        }
        context.update(self.admin_site.each_context(request))

        request.current_app = self.admin_site.name

        return TemplateResponse(
            request,
            self.change_user_password_template or
            'admin/auth/user/change_password.html',
            context,
        )

    def response_add(self, request, obj, post_url_continue=None):
        """
        Determines the HttpResponse for the add_view stage. It mostly defers to
        its superclass implementation but is customized because the User model
        has a slightly different workflow.
        """
        # We should allow further modification of the user just added i.e. the
        # 'Save' button should behave like the 'Save and continue editing'
        # button except in two scenarios:
        # * The user has pressed the 'Save and add another' button
        # * We are adding a user in a popup
        if '_addanother' not in request.POST and IS_POPUP_VAR not in request.POST:
            request.POST = request.POST.copy()
            request.POST['_continue'] = 1
        return super(UserProfileCombinedAdmin, self).response_add(request, obj, post_url_continue)

    def queryset(self, request):
        if request.user.is_superuser:
            qs = super(UserProfileCombinedAdmin, self).queryset(request)
            qs = qs.exclude(user__isnone=True)
            return qs
        else:
            return None

    def has_add_permission(self, request):
        if not request.user.is_superuser:
            return False
        return True

    def has_change_permission(self, request, obj=None):
        if not request.user.is_superuser:
            return False
        return True

    def has_delete_permission(self, request, obj=None):
        if not request.user.is_superuser:
            return False
        return True

    def get_model_perms(self, request):
        if not request.user.is_superuser:
            return {}
        return super(UserProfileCombinedAdmin, self).get_model_perms(request)


admin.site.register(UserProxy, UserProfileCombinedAdmin)


class OrderReturnItemInlineAdmin(admin.TabularInline):
    model = OrderReturnItem
    list_display = (
        u'id',
        'created',
        'modified',
        'order_return',
        'order',
        'order_line',
        # 'product',
        'vendor_product',
        'quantity',

        'stock_record',
        # 'vendor',
    )
    list_filter = ('order_return',)
    raw_id_fields = ('stock_record',)

    def get_queryset(self, request):
        """Limit to current vendor's return order lines"""

        qs = super(OrderReturnItemInlineAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.select_related().filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor.id)

        return super(OrderReturnItemInlineAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


class OrderReturnAdmin(admin.ModelAdmin):
    inlines = [OrderReturnItemInlineAdmin, ]
    list_display = (
        u'id',
        'created',
        'modified',
        'vendor',
        'customer',
        'order',
        'comments',
        'status',
    )

    def get_queryset(self, request):
        """Limit to current vendor's return orders."""

        qs = super(OrderReturnAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.select_related().filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor.id)

        if db_field.name == 'customer':
            kwargs["queryset"] = User.objects.filter(is_staff=False)

        return super(OrderReturnAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(OrderReturn, OrderReturnAdmin)


# class OrderReturnItemAdmin(admin.ModelAdmin):
#     list_display = (
#         u'id',
#         'created',
#         'modified',
#         'order_return',
#         'order',
#         'order_line',
#         'vendor_product',
#         # 'product',
#         'quantity',
#         'stock_record',
#         # 'vendor',
#     )
#     list_filter = ('created', 'modified', 'order_return', )
#     raw_id_fields = ( 'stock_record',)

#     def formfield_for_foreignkey(self, db_field, request, **kwargs):
#         """Limit choices to only your vendor."""

#         if db_field.name == 'vendor':
#             if not request.user.is_superuser:
#                 vendor_admin_user = VendorAdminUser.objects.get(
#                     user=request.user)
#                 kwargs["queryset"] = Vendor.objects.filter(
#                     pk=vendor_admin_user.vendor.id)

#         return super(OrderReturnItemAdmin, self).formfield_for_foreignkey(
#             db_field, request, **kwargs)

# admin.site.register(OrderReturnItem, OrderReturnItemAdmin)


class ReturnProductStockRecordAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        'created',
        'modified',
        'order_return',
        'order_return_item',
        'order',
        'vendor_product',
        # 'vendor',
        # 'product',
        'quantity',
        'moved_to_main_stock',
    )
    list_filter = (
        'order_return',
        'order_return_item',
        # 'vendor',
        'moved_to_main_stock',
    )
    # raw_id_fields = ('product',)

    def get_queryset(self, request):
        """Limit to current vendor's return stock."""

        qs = super(ReturnProductStockRecordAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.select_related().filter(vendor_product__vendor_id=vendor_admin_user.vendor_id)

    # def formfield_for_foreignkey(self, db_field, request, **kwargs):
    #     """Limit choices to only your vendor."""

    #     if db_field.name == 'vendor':
    #         if not request.user.is_superuser:
    #             vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
    #             kwargs["queryset"] = Vendor.objects.filter(pk=vendor_admin_user.vendor.id)


    #     return super(ReturnProductStockRecordAdmin, self).formfield_for_foreignkey(
    #         db_field, request, **kwargs)


admin.site.register(ReturnProductStockRecord, ReturnProductStockRecordAdmin)


admin.site.register(CustomerSummary)
admin.site.register(RegisteredYearCode)


# class CustomerCategoryForm(forms.ModelForm):
#     class Meta:
#         model = CustomerCategory
#         fields = '__all__'
#         widgets = {'vendor_products': autocomplete.ModelSelect2Multiple(url='vendorproduct-autocomplete'), }


@admin.register(CustomerCategory)
class CustomerCategoryAdmin(admin.ModelAdmin):
    list_display = (u'id', u'created', u'modified', u'title', u'description')
    form = make_ajax_form(CustomerCategory, {
        # fieldname: channel_name
        'vendor_products': 'vendor_products',
    })



@admin.register(PlatinumCustomerConfig)
class PlatinumCustomerConfigAdmin(admin.ModelAdmin):
    list_display = (u'id', u'created', u'modified', u'platinum_cust_cat')
    list_filter = ('platinum_cust_cat',)


@admin.register(CustomerCartDesc)
class CustomerCartDescAdmin(admin.ModelAdmin):
    form = make_ajax_form(CustomerCart, {
        # fieldname: channel_name
        'user_profile': 'customers'
    })



    list_display = (
        u'id',
        u'created',
        u'modified',
        u'user_profile',
        u'order_date',
        u'cart_text',
        u'cart_id',
    )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if 'queryset' in kwargs:
            kwargs['queryset'] = kwargs['queryset'].select_related()
        else:
            db = kwargs.pop('using', None)
            kwargs['queryset'] = db_field.rel.to._default_manager.using(db).complex_filter(db_field.rel.limit_choices_to).select_related()
        return super(CustomerCartDescAdmin, self).formfield_for_foreignkey(db_field, request, **kwargs)


class CustomerCartItemInline(admin.TabularInline):
    '''
    Tabular Inline View for CustomerCartItem
    '''
    model = CustomerCartItem


# class CustomerCartForm(forms.ModelForm):
#     class Meta:
#         model = CustomerCart
#         fields = '__all__'
#         widgets = {'user_profile': autocomplete.ModelSelect2(url='cust-autocomplete'), }


@admin.register(CustomerCart)
class CustomerCartAdmin(AjaxSelectAdmin):
    # form = CustomerCartForm

    form = make_ajax_form(CustomerCart, {
        # fieldname: channel_name
        'user_profile': 'customers'
    })

    inlines = [CustomerCartItemInline, ]
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'user_profile',
        u'order_date',
        u'cart_id',
    )


# @admin.register(CustomerCartItem)
# class CustomerCartItemAdmin(admin.ModelAdmin):
#     list_display = (
#         u'id',
#         u'created',
#         u'modified',
#         u'cust_cart',
#         u'item',
#         u'quantity',
#     )
#     list_filter = (u'created', u'modified', 'cust_cart')



@admin.register(CustomerCategoryPricing)
class CustomerCategoryPricingAdmin(admin.ModelAdmin):
    
    form = make_ajax_form(CustomerCategoryPricing, {
        # fieldname: channel_name
        'vendor_product': 'vendor_products',
    })

    list_display = (
        u'id',
        u'created',
        u'modified',
        u'vendor_product',
        u'customer_cat',
        u'discount_percent',
    )

    list_filter = ('customer_cat',)
    search_fields = ('id', 'vendor_product__product__title')


@admin.register(EmailSubscriber)
class EmailSubscriberAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        'email',
        'status',
        'subscribed_on'
    )

@admin.register(CustomerCategoryRewardPoint)
class CustomerCategoryRewardPointAdmin(admin.ModelAdmin):
    list_display = (u'id', u'created', u'modified', u'vendor_product', u'customer_category', u'reward_points')
    form = make_ajax_form(CustomerCategoryRewardPoint, {
        # fieldname: channel_name
        'vendor_product': 'vendor_products',
    })


admin.site.register(UserAddress)
admin.site.register(CustomerCategoryRewardPointPercentage)
admin.site.register(RewardPointPercentage)

class SmsConfigParamInline(admin.TabularInline):

    model = SmsConfigParam
    extra = 1
    list_display = (
        u'id',
        'created',
        'modified',
        'sms_config',
        'key',
        'value',
        
    )
    list_filter = ('sms_config','key',)

class SmsConfigAdmin(admin.ModelAdmin):

    model = SmsConfig
    list_display = (
        u'id',
        'created',
        'modified',
        'sms_api_name',
        'is_active',
    )
    search_fields = ('sms_api_name',)
    inlines = [SmsConfigParamInline, ]
    
admin.site.register(SmsConfig,SmsConfigAdmin)