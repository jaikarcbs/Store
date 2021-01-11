from django.forms import ModelChoiceField
from dal import autocomplete

# from your_countries_app.models import Country
from .models import VendorProduct, VendorAdminUser, Product, Category, Brand, Vendor,City
from accounts.models import UserProfile
from ajax_select import register, LookupChannel
from django.contrib.auth.models import User
from django.db.models import Q
from myecommshop.settings import SITE_URL, PRODUCT_UNIQUE, ECOMM_COUNTRY

# review: remove all django-autocomplete-light, instead use django ajax selects


class VendorProductAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        # Don't forget to filter out results depending on the visitor !
        if not self.request.user.is_authenticated:
            return VendorProduct.objects.none()
        qs = VendorProduct.objects.all().select_related('product').prefetch_related('vendor')
        if self.request.user.is_superuser:
            # return qs
            pass
        elif self.request.user.is_staff:
            vendor_admin_user = VendorAdminUser.objects.get(user=self.request.user)
            qs = qs.filter(vendor_id=vendor_admin_user.vendor_id, product__is_active=True, is_active=True)
        if self.q:
            qs = qs.filter(product__title__icontains=self.q)
        return qs


class ProductAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        # Don't forget to filter out results depending on the visitor !
        if not self.request.user.is_authenticated:
            return Product.objects.none()
        qs = Product.objects.all().select_related()
        if self.q:
            qs = qs.filter(title__icontains=self.q)
        return qs


class UserProfileAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        # Don't forget to filter out results depending on the visitor !
        if not self.request.user.is_authenticated:
            return UserProfile.objects.none()
        qs = UserProfile.objects.all()
        if self.q:
            qs = qs.filter(user__username__icontains=self.q)
        return qs

class UserAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        # Don't forget to filter out results depending on the visitor !
        if not self.request.user.is_authenticated:
            return User.objects.none()
        qs = User.objects.exclude(is_staff=True)
        if self.q:
            qs = qs.filter(username__icontains=self.q)
        return qs

class VendorProductChoiceField(ModelChoiceField):
    def label_from_instance(self, obj):
        return obj.get_title()

# review: django ajax selects


@register('customers')
class CustLookup(LookupChannel):
    model = UserProfile

    def get_query(self, q, request):
        # return self.model.objects.filter(user__username__icontains=q).select_related('user')
        if not request.user.is_authenticated:
            return self.model.objects.none()
        qs = self.model.objects.all().select_related('user')
        if q:
            qs = qs.filter(user__username__icontains=q)
        return qs[:20]

    def format_item_display(self, item):
        return item.user.username

        # return u"<span class='tag'>%s</span>" % item.name


@register('vendor_products')
class VPLookup(LookupChannel):
    model = VendorProduct

    def get_query(self, q, request):
        # return self.model.objects.filter(user__username__icontains=q).select_related('user')
        if not request.user.is_authenticated:
            return VendorProduct.objects.none()
        qs = self.model.objects.filter(product__is_active=True, is_active=True, vendor__status='approved').select_related('product')

        if request.user.is_superuser:
            # return qs
            pass
        elif request.user.is_staff:
            vendor_admin_user = VendorAdminUser.objects.get(user=self.request.user)
            qs = qs.filter(vendor_id=vendor_admin_user.vendor_id)

        if q:
            qs = qs.filter(product__title__icontains=q)

        return qs[:20]

    def format_item_display(self, item):
        return item.product.title
        # return u"<span class='tag'>%s</span>" % item.name


@register('products')
class ProdLookup(LookupChannel):
    model = Product

    def get_query(self, q, request):
        # return self.model.objects.filter(user__username__icontains=q).select_related('user')
        if not request.user.is_authenticated:
            return Product.objects.none()
        qs = self.model.objects.filter(is_active=True)
        # if request.user.is_superuser:
        #     # return qs
        #     pass
        # elif request.user.is_staff:
        #     vendor_admin_user = VendorAdminUser.objects.get(user=self.request.user)
        #     qs = qs.filter(vendor_id=vendor_admin_user.vendor_id, product__is_active=True, is_active=True)
        if q:
            qs = qs.filter(title__icontains=q)
        return qs[:20]

    def format_item_display(self, item):
        return item.title
        # return u"<span class='tag'>%s</span>" % item.name


@register('category')
class CatLookup(LookupChannel):
    model = Category

    def get_query(self, q, request):
        # return self.model.objects.filter(user__username__icontains=q).select_related('user')
        if not request.user.is_authenticated:
            return Category.objects.none()
        qs = self.model.objects.all()
        # if request.user.is_superuser:
        #     # return qs
        #     pass
        # elif request.user.is_staff:
        #     vendor_admin_user = VendorAdminUser.objects.get(user=self.request.user)
        #     qs = qs.filter(vendor_id=vendor_admin_user.vendor_id, product__is_active=True, is_active=True)
        if q:
            qs = qs.filter(name__icontains=q)
        return qs[:20]

    def format_item_display(self, item):
        return item.name
        # return u"<span class='tag'>%s</span>" % item.name


@register('brand')
class BrandLookup(LookupChannel):
    model = Brand

    def get_query(self, q, request):
        # return self.model.objects.filter(user__username__icontains=q).select_related('user')
        if not request.user.is_authenticated:
            return Brand.objects.none()
        qs = self.model.objects.all()
        # if request.user.is_superuser:
        #     # return qs
        #     pass
        # elif request.user.is_staff:
        #     vendor_admin_user = VendorAdminUser.objects.get(user=self.request.user)
        #     qs = qs.filter(vendor_id=vendor_admin_user.vendor_id, product__is_active=True, is_active=True)
        if q:
            qs = qs.filter(title__icontains=q)
        return qs[:20]

    def format_item_display(self, item):
        return item.title
        # return u"<span class='tag'>%s</span>" % item.name
@register('location')
class LocationLookup(LookupChannel):
    model = City

    def get_query(self, q, request):
        # return self.model.objects.filter(user__username__icontains=q).select_related('user')
        if not request.user.is_authenticated:
            return City.objects.none()
        qs = self.model.objects.all()
        # if request.user.is_superuser:
        #     # return qs
        #     pass
        # elif request.user.is_staff:
        #     vendor_admin_user = VendorAdminUser.objects.get(user=self.request.user)
        #     qs = qs.filter(vendor_id=vendor_admin_user.vendor_id, product__is_active=True, is_active=True)
        if q:
            qs = qs.filter(name__icontains=q)
        # print(qs,"dddddddd")
        return qs[:20]

    def format_item_display(self, item):
        return item.name
        # return u"<span class='tag'>%s</span>" % item.name


@register('staff_users')
class StaffUsersLookup(LookupChannel):
    model = User

    def get_query(self, q, request):
        # return self.model.objects.filter(user__username__icontains=q).select_related('user')
        if not request.user.is_authenticated:
            return User.objects.none()
        qs = self.model.objects.filter(is_staff=True)

        if not request.user.is_superuser:
            vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
            vendor_admin_users_qs = VendorAdminUser.objects.filter(vendor_id=vendor_admin_user.vendor_id)
            user_ids = [vendor_admin.user_id for vendor_admin in vendor_admin_users_qs]

            qs = qs.filter(pk__in=user_ids)

        if q:
            qs = qs.filter(username__icontains=q)
        return qs[:20]

    def format_item_display(self, item):
        return item.username
        # return u"<span class='tag'>%s</span>" % item.name


@register('cust_users')
class CustUsersLookup(LookupChannel):
    model = User

    def get_query(self, q, request):
        # return self.model.objects.filter(user__username__icontains=q).select_related('user')
        if not request.user.is_authenticated:
            return User.objects.none()
        qs = self.model.objects.filter(is_staff=False)

        if not request.user.is_superuser:
            vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
            vendor_admin_users_qs = VendorAdminUser.objects.filter(vendor_id=vendor_admin_user.vendor_id)
            user_ids = [vendor_admin.user_id for vendor_admin in vendor_admin_users_qs]

            qs = qs.filter(pk__in=user_ids)

        if q:
            qs = qs.filter(username__icontains=q)
        return qs[:20]

    def format_item_display(self, item):
        return item.username
        # return u"<span class='tag'>%s</span>" % item.name


@register('vendors')
class VendorLookup(LookupChannel):
    model = Vendor

    def get_query(self, q, request):
        # return self.model.objects.filter(user__username__icontains=q).select_related('user')
        if not request.user.is_authenticated:
            return Vendor.objects.none()
        qs = self.model.objects.all()
        # if request.user.is_superuser:
        #     # return qs
        #     pass
        # elif request.user.is_staff:
        #     vendor_admin_user = VendorAdminUser.objects.get(user=self.request.user)
        #     qs = qs.filter(vendor_id=vendor_admin_user.vendor_id, product__is_active=True, is_active=True)
        if q:
            qs = qs.filter(title__icontains=q)
        return qs[:20]

    def format_item_display(self, item):
        return item.title
        # return u"<span class='tag'>%s</span>" % item.name


# review: autocomplete in admin
# user profile -- customers
# user --staff_users
# Brand
# category
# vendor_product
# product

@register('brand_products')
class VPLookup(LookupChannel):
    model = VendorProduct

    def get_query(self, q, request):
        # return self.model.objects.filter(user__username__icontains=q).select_related('user')
        if not request.user.is_authenticated:
            return VendorProduct.objects.none()
        qs = self.model.objects.filter(product__is_active=True, is_active=True, vendor__status='approved').select_related('product')

        if request.user.is_superuser:
            # return qs
            pass
        elif request.user.is_staff:
            vendor_admin_user = VendorAdminUser.objects.get(user=self.request.user)
            qs = qs.filter(vendor_id=vendor_admin_user.vendor_id)

        if q:
            criteria= Q(Q(product__prod_id__icontains=q) | Q(product__title__icontains=q))
            qs = qs.filter(criteria)

        return qs[:20]

    def format_item_display(self, item):
        if PRODUCT_UNIQUE == "PROD_ID":
            return "%s  %s-%s" %(item.product.prod_id, item.product.title, item.product.brand_info)
        else:
            return "%s-%s" %(item.product.title, item.product.brand_info)
        
