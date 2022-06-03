import logging

import phonenumbers
from captcha.fields import CaptchaField
from django import forms
from phonenumbers import NumberParseException

from accounts.models import UserProfile, CustomerCartDesc, UserAddress
from catalog.models import Vendor, StateProvince, City, ZipCode, Country,VendorZipCode,Subscription,Package
from django.contrib.auth.models import User
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, ButtonHolder, Submit, Div, Field, HTML
from django.forms.models import modelformset_factory
from checkout.models import Order, OrderItem, OrderReturn, OrderReturnItem, OrderReturnReason,OrderCancelItem, OrderCancel,Refund
from checkout.models import ProductStockSummary
from django.utils.safestring import mark_safe
# from django.db.models.loading import get_model
from django.db.models import Q

from django.core.mail import send_mail
from myecommshop.settings import EMAIL_SUPERADMIN_USER, EMAIL_HOST_USER, DEFAULT_FALLBACK_CITY,ECOMM_COUNTRY
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm

from django.conf import settings
import unicodedata
from django.contrib.auth import (
    authenticate, get_user_model, password_validation,
)
from django.contrib.auth.hashers import (
    UNUSABLE_PASSWORD_PREFIX, identify_hasher,
)
from django.contrib.auth.tokens import default_token_generator
from django.contrib.sites.shortcuts import get_current_site
from django.template import loader
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.utils.text import capfirst
from django.utils.translation import gettext, gettext_lazy as _

from catalog.models import Product

UserModel = get_user_model()
import myutils.postcodes  as postcodes
api  = postcodes.Api(debug_http=True)


logger = logging.getLogger(__name__)

from django.contrib.auth.forms import PasswordResetForm

class UsernameField(forms.CharField):
    def to_python(self, value):
        return unicodedata.normalize('NFKC', super().to_python(value))

class AuthenticationForm(forms.Form):
    """
    Base class for authenticating users. Extend this to get a form that accepts
    username/password logins.
    """
    username = UsernameField(widget=forms.TextInput(attrs={'autofocus': True}))
    password = forms.CharField(
        label=_("Password"),
        strip=False,
        widget=forms.PasswordInput,
    )

    error_messages = {
        'invalid_login': _(
            "Please enter a correct %(username)s and password. Note that both "
            "fields may be case-sensitive."
        ),
        'inactive': _("This account is inactive."),
    }

    def __init__(self, request=None, *args, **kwargs):
        """
        The 'request' parameter is set for custom auth use by subclasses.
        The form data comes in via the standard 'data' kwarg.
        """
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

        # Set the max length and label for the "username" field.
        self.username_field = UserModel._meta.get_field(UserModel.USERNAME_FIELD)
        self.fields['username'].max_length = self.username_field.max_length or 254
        if self.fields['username'].label is None:
            self.fields['username'].label = capfirst(self.username_field.verbose_name)

    def clean(self):
        username = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')

        if username is not None and password:
            # if settings.ECOMM_COUNTRY == "IN":
            if '@' in username:
                user=User.objects.get(email=username)
                self.user_cache = authenticate(self.request, username=user, password=password)
                
            else:
                self.user_cache = authenticate(self.request, username=username, password=password)
            # else:
            #     self.user_cache = authenticate(self.request, username=username, password=password)
                


            # self.user_cache = authenticate(self.request, username=username, password=password)
            if self.user_cache is None:
                raise self.get_invalid_login_error()
            else:
                self.confirm_login_allowed(self.user_cache)

        return self.cleaned_data

    def confirm_login_allowed(self, user):
        """
        Controls whether the given User may log in. This is a policy setting,
        independent of end-user authentication. This default behavior is to
        allow login by active users, and reject login by inactive users.

        If the given user cannot log in, this method should raise a
        ``forms.ValidationError``.

        If the given user may log in, this method should return None.
        """
        if not user.is_active:
            raise forms.ValidationError(
                self.error_messages['inactive'],
                code='inactive',
            )

    def get_user(self):
        return self.user_cache

    def get_invalid_login_error(self):
        return forms.ValidationError(
            self.error_messages['invalid_login'],
            code='invalid_login',
            params={'username': self.username_field.verbose_name},
        )

class EmailValidationOnForgotPassword(PasswordResetForm):

    def clean_email(self):
        email = self.cleaned_data['email']
        if not User.objects.filter(email__iexact=email).exists():
            msg = ("User does not exist with this Email ID. Please register.")
            self.add_error('email', msg)
        return email


class UserField(forms.CharField):

    def clean(self, value):
        super(UserField, self).clean(value)
        try:
            User.objects.get(username=value)
            raise forms.ValidationError(
                "This Mobile Phone Number is already registered.")
        except User.DoesNotExist:
            return value


class UserCreateForm(UserCreationForm):
    # email = forms.EmailField(required=True)
    # username = UserField()
    class Meta:
        model = User
        fields = ("username", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super(UserCreateForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        # self.helper.form_class = 'form-horizontal'
        # self.helper.label_class = 'col-lg-2'
        # self.helper.field_class = 'col-lg-8'
        self.helper.layout = Layout(

            Fieldset('',
                     'username',
                     'password1',
                     'password2', ),
            # ButtonHolder(
            #     Submit('submit', 'Submit', )
            # )
        )

    def clean(self):
        # print self.cleaned_data

        cleaned_data = super(UserCreateForm, self).clean()
        username = self.cleaned_data.get('username')
        if username:
            try:
                User.objects.get(username=username)
                raise forms.ValidationError(
                    "This Mobile Phone Number is already registered.")
            except User.DoesNotExist:
                pass

        return self.cleaned_data


# clean email field
    # def clean_email(self):
    #     email = self.cleaned_data["email"]
    #     try:
    #         User._default_manager.get(email=email)
    #     except User.DoesNotExist:
    #         return email
    #     raise forms.ValidationError('duplicate email')

    # def save(self, commit=True):
    #     user = super(UserCreateForm, self).save(commit=False)
    #     user.email = self.cleaned_data["email"]
    #     if commit:
    #         user.save()
    #     return user


class UserPreferredVendorForm(forms.Form):

    def clean(self):
        cleaned_data = super(UserPreferredVendorForm, self).clean()
        is_selected = False
        for key, value in cleaned_data.items():
            if value:
                is_selected = True

        if not is_selected:
            raise forms.ValidationError(
                "Atleast one vendor needs to be selected !")

    def __init__(self, *args, **kwargs):
        city = kwargs.pop('city')
        super(UserPreferredVendorForm, self).__init__(*args, **kwargs)

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            # ButtonHolder(
            #                 Submit('submit', 'Submit', )
            #             ),
        )

        if city:
            #  build the vendor list on the fly *******************************
            preferred_vendors = Vendor.objects.filter(locations__id=city.id, status='approved')
            # preferred_vendors=Vendor.objects.filter(city = city, status='approved')

            city_name = None
            city_name = city.name
            # if no vendors in current city ************
            # show the vendors in the capital city of the city's state
            # city =None
            fldset = Fieldset('Following Vendors serve to your area - %s ' % city_name)
            if preferred_vendors.count() == 0:
                capital_city_qs = City.objects.filter(state_id=city.state_id, is_capital=True)
                district_cities = city.district.cities.all()
                if district_cities:
                    preferred_vendors = Vendor.objects.filter(locations__in=district_cities, status='approved')\
                        .distinct()
                if preferred_vendors.count() == 0 and capital_city_qs:
                    preferred_vendors = Vendor.objects.filter(locations__id=capital_city_qs[0].id, status='approved')

                    if preferred_vendors.count() == 0:
                        preferred_vendors = Vendor.objects.filter(locations__name=DEFAULT_FALLBACK_CITY, status='approved')

            if preferred_vendors.count() == 0:
                logger.error('No Vendors in your city %s or nearest city %s, while registration' %
                             (city.name, city_name))
                fldset = Fieldset('No Vendors in your city or nearest city ')

            self.helper.layout.insert(0, fldset)

            field_label = None
            field_name = None
            for vendor in preferred_vendors:
                field_name = 'vendor:%s' % vendor.id
                field_label = '%s' % vendor.title
                self.fields[field_name] = forms.BooleanField(label=field_label)
                self.fields[field_name].required = False
                self.fields[field_name].initial = True
                fldset.append(field_name)


class UserProfileForm(forms.ModelForm):

    class Meta:
        model = UserProfile
        # bad idea. shd be using fields ...
        exclude = ('user', 'activation_key', 'key_expires', 'nth_customer_in_city', 'city_soundex_code', 'registered_year_code', )

    def __init__(self, *args, **kwargs):
        super(UserProfileForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.fields['billing_city_name'].required = False
        self.fields['shipping_city_name'].required = False
        self.fields['shipping_city'].required = False
        self.fields['shipping_city'].required = False
        self.fields['shipping_state'].required = False
        self.fields['billing_state'].required= False
        self.fields['shipping_county'].required= False
        self.fields['billing_county'].required= False
        if settings.PINCODE_VALIDATE:
            self.fields['shipping_zip'].required= True
        self.fields['billing_zip'].required= False

        if ECOMM_COUNTRY == 'UK':
            self.fields['shipping_city_name'].label = "Shipping Town"
            self.fields['billing_city_name'].label = "Billing Town"
            self.fields['shipping_zip'].label = "Shipping Postcode"
            self.fields['billing_zip'].label = "Billing Postcode"
            self.fields['billing_city_name'].required = False
            self.fields['shipping_city_name'].required = False
            self.fields['shipping_city'].required = False
            self.fields['shipping_city'].required = False
            self.fields['shipping_state'].required = False
            self.fields['billing_state'].required= False
            self.fields['shipping_county'].required= False
            self.fields['billing_county'].required= False
            self.fields['phone'].required= False

            self.helper.layout = Layout(
                Fieldset('Contact Info',
                         'city',
                         'email',
                         'phone', ),
                Fieldset('Other Info',


                         'registered_under_gst',
                         'gst_no',
                         ),


                Fieldset('Shipping Info',

                         'shipping_name',
                         'shipping_address_1',
                         'shipping_address_2',
                         'shipping_city_name',
                         'shipping_city2',
                         'shipping_county',
                         'shipping_country',
                         'shipping_zip',),
                Fieldset('Billing Info',

                         'billing_name',
                         'billing_address_1',
                         'billing_address_2',
                         'billing_city_name',
                         'billing_city2',
                         'billing_county',
                         'billing_country',
                         'billing_zip',
                         ),
                ButtonHolder(
                    Submit('submit', 'Submit', )
                )
            )
        else:
            self.helper.layout = Layout(
            Fieldset('Contact Info',
                     'city',
                     'email',
                     'phone', ),
            Fieldset('Other Info',


                     'registered_under_gst',
                     'gst_no',
                     ),


            Fieldset('Shipping Info',

                     'shipping_name',
                     'shipping_address_1',
                     'shipping_address_2',
                     'shipping_city',
                     'shipping_city2',
                     'shipping_state',
                     'shipping_country',
                     'shipping_zip',),
            Fieldset('Billing Info',

                     'billing_name',
                     'billing_address_1',
                     'billing_address_2',
                     'billing_city',
                     'billing_city2',
                     'billing_state',
                     'billing_country',
                     'billing_zip',
                     ),
            ButtonHolder(
                Submit('submit', 'Submit', )
            )
        )

    def clean(self):
        cleaned_data = super(UserProfileForm, self).clean()
        shipping_zip = None
        if settings.PINCODE_VALIDATE and 'shipping_zip' in cleaned_data.keys():
            shipping_zip = cleaned_data['shipping_zip']
        # billing_zip = cleaned_data['billing_zip']
        billing_zip = None
        if 'billing_zip' in cleaned_data.keys():

            billing_zip = cleaned_data['billing_zip']
        exist_city = cleaned_data['city']
        if settings.ECOMM_COUNTRY == "UK":
            if shipping_zip:
                try:
                    postcode_valid = api.is_postcode_valid(shipping_zip)
                except Exception as e:
                    # self.add_error('shipping_zip', 'Enter valid Postcode!')
                    pass
                    # raise
                
                # if postcode_valid:
                # postcodes_split = str(shipping_zip).split(" ")
                # outcode = postcodes_split[0]   
                # zipcode = VendorZipCode.objects.filter(outward_code=outcode).first()
                # if zipcode:
                #     pass
                    # try:
                    #     data = api.get_postcode(shipping_zip)
                    # except:
                    #     data = {}
                    # # print(data,'shshsh',shipping_zip)
                    # status = data.get('status')
                    # result = data.get('result')
                    # if status == 200:
              
                    #     self.cleaned_data['shipping_city_name'] = result.get('admin_district')
                    #     self.cleaned_data['shipping_city2'] = result.get('admin_district')
                    #     self.cleaned_data['shipping_county'] = result.get('region')
                    #     self.cleaned_data['shipping_country'] = result.get('country')

                    #     # if not exist_city:
                    #     #     self.cleaned_data['city'] = result.get('region')

                    #     if not billing_zip:
                    #         self.cleaned_data['billing_zip'] = shipping_zip
                    #         self.cleaned_data['billing_city2'] = result.get('admin_district')
                    #         self.cleaned_data['billing_city_name'] = result.get('admin_district')
                    #         self.cleaned_data['billing_county'] = result.get('region')
                    #         self.cleaned_data['billing_country'] = result.get('country')
                    # else:
                    #     self.add_error('shipping_zip', 'Provided Postcode currently not serviceable!')
                    # except VendorZipCode.DoesNotExist:
                        # self.add_error('shipping_zip', 'Provided Postcode currently not serviceable!')
                # else:
                    # self.add_error('shipping_zip', 'Enter valid Postcode!')

            else:
                self.add_error('shipping_zip', 'Enter valid Postcode!')

            # if billing_zip:
            #     pass
                # try:
                # postcodes_split = str(billing_zip).split(" ")
                # outcode = postcodes_split[0]   
                # zipcode = VendorZipCode.objects.filter(outward_code=outcode).first()
                # # zipcode = VendorZipCode.objects.get(outward_code=outcode)

                # if zipcode:
                    #     city = zipcode.city
                    #     if city is None:
                    #         district = zipcode.district
                    #         city = district.cities.filter(is_capital=True).first()

                    #     self.cleaned_data['billing_city'] = city
                    #     self.cleaned_data['billing_city2'] = city.name
                    #     self.cleaned_data['billing_state'] = zipcode.state
                    #     self.cleaned_data['billing_country'] = zipcode.country
                # except VendorZipCode.DoesNotExist:
                # else:
                #     self.add_error('billing_zip', 'Provided pincode currently not serviceable!')



        else:
            if settings.PINCODE_VALIDATE:
                if shipping_zip:
                    try:
                        zipcode = ZipCode.objects.get(zipcode=shipping_zip)
                        if zipcode:
                            city = zipcode.city
                            if city is None:
                                district = zipcode.district
                                city = district.cities.filter(is_capital=True).first()
                                if city:
                                    self.cleaned_data['shipping_city2'] = city.name
                                    self.cleaned_data['billing_city2'] = city.name

                            self.cleaned_data['shipping_city'] = city
                            # self.cleaned_data['shipping_city2'] = city.name
                            self.cleaned_data['shipping_state'] = zipcode.state
                            self.cleaned_data['shipping_country'] = zipcode.country

                            if not exist_city:
                                self.cleaned_data['city'] = city

                            if not billing_zip:
                                self.cleaned_data['billing_zip'] = shipping_zip
                                self.cleaned_data['billing_city'] = city
                                # self.cleaned_data['billing_city2'] = city.name
                                self.cleaned_data['billing_state'] = zipcode.state
                                self.cleaned_data['billing_country'] = zipcode.country

                    except ZipCode.DoesNotExist:
                        self.add_error('shipping_zip', 'Provided pincode currently not serviceable!')
                else:
                    self.add_error('shipping_zip', 'Enter valid pincode!')

                if billing_zip:
                    try:
                        zipcode = ZipCode.objects.get(zipcode=billing_zip)

                        if zipcode:
                            city = zipcode.city
                            if city is None:
                                district = zipcode.district
                                city = district.cities.filter(is_capital=True).first()

                            self.cleaned_data['billing_city'] = city
                            self.cleaned_data['billing_city2'] = city.name
                            self.cleaned_data['billing_state'] = zipcode.state
                            self.cleaned_data['billing_country'] = zipcode.country
                    except ZipCode.DoesNotExist:
                        self.add_error('billing_zip', 'Provided pincode currently not serviceable!')

        return self.cleaned_data

    # def clean_city(self):
    #     if not self.cleaned_data['city']:
    #             raise forms.ValidationError('City is required to determine the list of preferred vendors !')
    #
    #     return self.cleaned_data['city']

    def clean_phone(self):
        if settings.ECOMM_COUNTRY == "UK":
            return self.cleaned_data['phone']
        else:
            phone = self.cleaned_data['phone']
            # if settings.ECOMM_COUNTRY == "UK":
            #     country_code = '+44'
            #     country_name = 'GB'
            # else:
            country_code = '+91'
            country_name = 'IN'

            if not phone.startswith(country_code):
                phone_with_country_code = country_code + phone

            try:
                # if settings.ECOMM_COUNTRY == "UK":
                #     z = phonenumbers.parse(phone, country_name)  # phone number must include country code (e.g India '+91')
                # else:
                z = phonenumbers.parse(phone_with_country_code, country_name)  # phone number must include country code (e.g India '+91')
                # print(z,'zzzzzz')
                # print(z.national_number,'djdjdj')
                # print(phonenumbers.format_number(z, phonenumbers.PhoneNumberFormat.NATIONAL))
                if phonenumbers.is_possible_number(z) and phonenumbers.is_valid_number(z):
                    return self.cleaned_data['phone']
                else:
                    # self.add_error('phone', 'This number is not valid!')
                    raise forms.ValidationError('This number is not valid')
            except NumberParseException as e:
                raise forms.ValidationError('This number is not valid')
                # self.add_error('phone', 'This number is not valid!')
                
    def clean_email(self):
        if settings.EMAIL_MANDATORY:
            email = self.cleaned_data['email']
            if not email:
                raise forms.ValidationError('This is a required field !')

            if self.instance.pk:
                try:
                    UserProfile.objects.exclude(id=self.instance.pk).get(email=email)
                    raise forms.ValidationError('There is already a user registered with this emailid !')

                except UserProfile.MultipleObjectsReturned:
                    raise forms.ValidationError('There is already a user registered with this emailid !')

                except UserProfile.DoesNotExist:
                    pass

            else:

                try:
                    UserProfile.objects.get(email=email)
                    raise forms.ValidationError('There is already a user registered with this emailid !')

                except UserProfile.MultipleObjectsReturned:
                    raise forms.ValidationError('There is already a user registered with this emailid !')

                except UserProfile.DoesNotExist:
                    pass
                    # return email

        return self.cleaned_data.get('email')

    # clean email field
    # def clean_email(self):
    #     email = self.cleaned_data["email"]
    #     try:
    #         User._default_manager.get(email=email)
    #     except User.DoesNotExist:
    #         return email
    #     raise forms.ValidationError('duplicate email')

    # def clean_doctor_registration_no(self):
    #     is_doctor = self.cleaned_data['is_doctor']
    #     doctor_registration_no = self.cleaned_data['doctor_registration_no']
    #     if is_doctor == True and not doctor_registration_no:
    #         # and doctor_registration_no.strip() == '':
    #         raise forms.ValidationError('This is a required field !')

    #     if is_doctor == True and doctor_registration_no.strip() == '':
    #         raise forms.ValidationError('This is a required field !')

    #     return self.cleaned_data['doctor_registration_no']

    def clean_gst_no(self):
        registered_under_gst = self.cleaned_data.get('registered_under_gst', None)

        gst_no = self.cleaned_data.get('gst_no', None)

        if registered_under_gst:

            if not gst_no:
                raise forms.ValidationError('This is a required field !')

        return self.cleaned_data['gst_no']

# userprofile form for setting the
# shp addr and blg addr on order save in user profile
# ***************


# class UserProfileUpdateForm(forms.ModelForm):

#     class Meta:
#         model = UserProfile
#         # bad idea. shd be using fields ...
#         exclude = ('user', 'activation_key', 'key_expires', 'nth_customer_in_city', 'city_soundex_code', 'registered_year_code',
#                    'email', 'phone')

#     def __init__(self, *args, **kwargs):
#         super(UserProfileUpdateForm, self).__init__(*args, **kwargs)
#         self.helper = FormHelper()
#         self.helper.form_tag = False
#         self.helper.layout = Layout(
#             Fieldset('Contact Info',
#                      'city',
#                      'email',
#                      'phone', ),
#             Fieldset('Other Info',

#                      'is_doctor',
#                      'doctor_registration_no',

#                      'registered_under_gst',
#                      'gst_no',
#                      ),


#             Fieldset('Shipping Info',

#                      'shipping_name',
#                      'shipping_address_1',
#                      'shipping_address_2',
#                      'shipping_city',
#                      'shipping_city2',
#                      'shipping_state',
#                      'shipping_country',
#                      'shipping_zip',),
#             Fieldset('Billing Info',

#                      'billing_name',
#                      'billing_address_1',
#                      'billing_address_2',
#                      'billing_city',
#                      'billing_city2',
#                      'billing_state',
#                      'billing_country',
#                      'billing_zip',
#                      ),
#             ButtonHolder(
#                 Submit('submit', 'Submit', )
#             )
#         )

#     def clean_city(self):
#         if not self.cleaned_data['city']:
#             raise forms.ValidationError('City is required to determine the list of preferred vendors !')

#         return self.cleaned_data['city']

#     # def clean_email(self):
#     #     email = self.cleaned_data['email']
#     #     if not email:
#     #         raise forms.ValidationError('This is a required field !')

#     #     try:
#     #         UserProfile.objects.get(email=email)
#     #         raise forms.ValidationError('There is already a user registered with this emailid !')

#     #     except UserProfile.MultipleObjectsReturned:
#     #         raise forms.ValidationError('There is already a user registered with this emailid !')

#     #     except UserProfile.DoesNotExist:
#     #         pass
#     #         # return email

#     #     return self.cleaned_data['email']

#     def clean_doctor_registration_no(self):
#         is_doctor = self.cleaned_data['is_doctor']
#         doctor_registration_no = self.cleaned_data['doctor_registration_no']
#         if is_doctor == True and not doctor_registration_no:
#             # and doctor_registration_no.strip() == '':
#             raise forms.ValidationError('This is a required field !')

#         if is_doctor == True and doctor_registration_no.strip() == '':
#             raise forms.ValidationError('This is a required field !')

#         return self.cleaned_data['doctor_registration_no']

#     def clean_gst_no(self):
#         registered_under_gst = self.cleaned_data.get('registered_under_gst', None)

#         gst_no = self.cleaned_data.get('gst_no', None)

#         if registered_under_gst:

#             if not gst_no:
#                 raise forms.ValidationError('This is a required field !')

#         return self.cleaned_data['gst_no']

# # userprofile form for setting the
# # shp addr and blg addr on order save in user profile
# # ***************


class UserProfileForm2(forms.ModelForm):

    class Meta:
        model = UserProfile
        exclude = ('user', 'city', 'is_doctor', 'doctor_registration_no', 'nth_customer_in_city','customer_cat')

    # def __init__(self, *args, **kwargs):
    #     super(UserProfileForm, self).__init__(*args, **kwargs)
    #     self.helper = FormHelper()
    #     self.helper.form_tag = False
    #     self.helper.layout = Layout(
    #         Fieldset( 'Contact Info',
    #             'city',
    #             'email',
    #             'phone', ),
    #         Fieldset('Other Info',

    #             'is_doctor',
    #             'doctor_registration_no',),
    #         Fieldset('Shipping Info',

    #             'shipping_name',
    #             'shipping_address_1',
    #             'shipping_address_2',
    #             'shipping_city',
    #             'shipping_state',
    #             'shipping_country',
    #             'shipping_zip',),
    #         Fieldset('Billing Info',

    #             'billing_name',
    #             'billing_address_1',
    #             'billing_address_2',
    #             'billing_city',
    #             'billing_state',
    #             'billing_country',
    #             'billing_zip',
    #             ),
    #         ButtonHolder(
    #             Submit('submit', 'Submit', )
    #         )
    #     )

    # def clean_city(self):
    #     if not self.cleaned_data['city'] :
    #         raise forms.ValidationError('City is required to determine the list of preferred vendors !')

    #     return self.cleaned_data['city']

    def clean_email(self):
        if not self.cleaned_data['email']:
            raise forms.ValidationError('This is a required field !')

        return self.cleaned_data['email']


class UsernameChangeForm(forms.Form):
    current_username = forms.CharField(max_length=30)
    new_username = forms.CharField(max_length=30)

    def __init__(self, *args, **kwargs):
        super(UsernameChangeForm, self).__init__(*args, **kwargs)
        self.fields['current_username'].widget.attrs['readonly'] = True

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset('Change Username',

                     'current_username',
                     'new_username',
                     ),
            ButtonHolder(
                Submit('submit', 'Submit', )
            )
        )

    def clean(self):
        # cleaned_data = super(UsernameChangeForm, self).clean()

        current_username = self.cleaned_data.get('current_username')
        new_username = self.cleaned_data.get('new_username')

        try:
            User.objects.get(~Q(username=current_username), username=new_username)
            raise forms.ValidationError(
                "Someone is already using this username. Please pick another.")
        except User.DoesNotExist:
            pass


class VendorAdminCreateForm(forms.Form):
    # TODO: Define form fields here
    username = UserField(max_length=30)
    useremail = forms.EmailField(max_length=50)
    password = forms.CharField(widget=forms.PasswordInput())
    password_confirmation = forms.CharField(widget=forms.PasswordInput())

    def clean_useremail(self):
        email = self.cleaned_data['useremail']
        # if not self.cleaned_data['useremail'] :
        #     raise forms.ValidationError('This is a required field !')

        try:
            User._default_manager.get(email=email)
            raise forms.ValidationError('There is already a user registered with this emailid !')

        except User.MultipleObjectsReturned:
            raise forms.ValidationError('There is already a user registered with this emailid !')

        except User.DoesNotExist:
            pass
            # return email

        return self.cleaned_data['useremail']

    def clean_password(self):
        if self.data['password'] != self.data['password_confirmation']:
            raise forms.ValidationError('Passwords are not the same')
        return self.data['password']
    # def clean_pincode(self):
    #     r=requests.get('https://api.postcodes.io/postcodes/pincode/validate/user',auth=('user','pass'))
    #     r.status_code
    #     r.headers['content-type']
    #     r.encoding
    #     r.text
    #     r.json()
    #     return self.data['pincode']

    def clean(self, *args, **kwargs):
        
        # self.clean_pincode()
        self.clean_password()
        return super(VendorAdminCreateForm, self).clean(*args, **kwargs)



class VendorCreationForm(forms.ModelForm):
    # username = UserField(max_length=30)
    # useremail = forms.EmailField(max_length=50)
    phone_number = forms.CharField(max_length=10)
    # password_confirmation = forms.CharField(widget=forms.PasswordInput())

    # exclude = ('status',)
    
    def __init__(self, *args, **kwargs):
        super(VendorCreationForm, self).__init__(*args, **kwargs)
        self.fields['state'].required = True
        self.fields['city'].required = True

        if ECOMM_COUNTRY=='UK':
            self.fields['bank_ifsc_code'].label = "Bank Sort Code"
            self.fields['city_name'].label = "Town"
            self.fields['zipcode'].label = "Postcode"
            self.fields['pan_number'].label = "Vat Number"
            self.fields['all_postcode'].label = "Servicing All Postcode"
            self.fields['pan_number'].required=True
            self.fields['gst_registration_no'].widget = forms.HiddenInput()
            self.fields['gst_registration_no'].required = False
            self.fields['city'].required = False
            self.fields['state'].required = False
            self.fields['city_name'].required = False
            self.fields['county'].required = False
            self.fields['status'].initial=Vendor.VENDOR_STATUSES.approved

        else:
            self.fields['status'].widget = forms.HiddenInput()

    # def __init__(self, *args, **kwargs):
    #     super(VendorCreationForm, self).__init__(*args, **kwargs)
    #     self.helper = FormHelper()
    #     self.helper.form_tag = False
    #     self.helper.layout = Layout(
    #         Fieldset(
    #             'Vendor Details',
    #             'title',
    #             'description',
    #             'company_type',
    #             'year_established',
    #             'no_of_employees',
    #             'logo',
    #             'punch_line',
    #             'addressline1',
    #             'addressline2',
    #             'city',
    #             'state',
    #             'zipcode',

    #             'phone_number',
    #             'fax',
    #             'email',

    #             'contact_person',
    #             'contact_person_email',
    #             'contact_person_phone',

    #             'locations',

    #             'exact_business_name',
    #             'pan_number',

    #             'tin',
    #             'tan',

    #             'gst_registration_no',

    #             'bank_account_name',
    #             'bank_account_no',
    #             'bank_ifsc_code',
    #             'do_you_sell_online',
    #             'no_of_outlets',
    #             'product_categories_interested_in',
    #             'website',
    #         ),
    #         Fieldset(
    #             'Vendor Admin Details',
    #             'username',
    #             'useremail',
    #             'password',
    #             'password_confirmation',
    #         ),

    #         # ButtonHolder(
    #         #     Submit('submit', 'Submit', )
    #         # )
    #     )

    # def clean_useremail(self):
    #     email = self.cleaned_data['useremail']
    #     # if not self.cleaned_data['useremail'] :
    #     #     raise forms.ValidationError('This is a required field !')

    #     try:
    #         User._default_manager.get(email=email)
    #         raise forms.ValidationError('There is already a user registered with this emailid !')

    #     except User.MultipleObjectsReturned:
    #         raise forms.ValidationError('There is already a user registered with this emailid !')

    #     except User.DoesNotExist:
    #         pass
    #         # return email

    #     return self.cleaned_data['useremail']

    # def clean_password(self):
    #     if self.data['password'] != self.data['password_confirmation']:
    #         raise forms.ValidationError('Passwords are not the same')
    #     return self.data['password']

    # def clean(self, *args, **kwargs):
    #     self.clean_password()
    #     return super(VendorCreationForm, self).clean(*args, **kwargs)

    class Meta:
        # fields = '__all__'
        model = Vendor
        fields = (

            'title',
            'description',

            'company_type',
            'year_established',
            'no_of_employees',
            'logo',
            'landing_page_banner',
            'signature_seal',
            'punch_line',
            'addressline1',
            'addressline2',
            'state',
            'city',
            'zipcode',
            'phone_number',
            'fax',
            'email',
            'contact_person',
            'contact_person_email',
            'contact_person_phone',
            'exact_business_name',
            'pan_number',
            'status',
            # 'tin',
            # 'tan',
            # 'cst',
            'gst_registration_no',
            'meta_keywords',
            'meta_description',
            'drug_license_number',
            'drug_license_date',
            'bank_account_name',
            'bank_account_no',
            'bank_ifsc_code',
            'do_you_sell_online',
            'no_of_outlets',
            'product_categories_interested_in',
            'website',
            'locations',
            'brands',
            'county',
            'city_name',
            'all_postcode',


        )

    def clean_zipcode(self):
        import requests
        data = self.cleaned_data['zipcode']
        if not data:
            self.add_error(data,'This field is required')
        if ECOMM_COUNTRY == 'UK':
            postcode = api.is_postcode_valid(data)
            # r = requests.get('https://api.postcodes.io/postcodes/%s/validate' % (data,))
            # print(postcode)
            # is_valid = r.json().get('result')
            if not postcode:
                raise forms.ValidationError("Invalid Postcode")
        return data

    def clean_phone_number(self):
        phone_number = self.cleaned_data['phone_number']
        if not phone_number:
            self.add_error(data,'This field is required')
        if settings.ECOMM_COUNTRY == "UK":
            phone = self.cleaned_data['phone_number']
            country_code = '+44'
            country_name = 'GB'
            if not phone.startswith(country_code):
                phone_with_country_code = country_code + phone
            else:
                in_phone = phone

            try:
                z = phonenumbers.parse(phone, country_name)  # phone number must include country code (e.g India '+91')
                # print(z,'zzzzzz')
                # print(phonenumbers.format_number(z, phonenumbers.PhoneNumberFormat.NATIONAL))
                if phonenumbers.is_possible_number(z) and phonenumbers.is_valid_number(z):
                    return self.cleaned_data['phone_number']
                else:
                    # self.add_error('phone', 'This number is not valid!')
                    raise forms.ValidationError('This number is not valid')
            except NumberParseException as e:
                raise forms.ValidationError('This number is not valid')
                # self.add_error('phone', 'This number is not valid!')
        else:
                
            return phone_number
   

# class HiddenInputWithText(forms.TextInput):
#     input_type = 'hidden'

#     def __init__(self, *args, **kwargs):
#         super(HiddenInputWithText, self).__init__(*args, **kwargs)
#         self.attrs = kwargs.get('attrs', {})
#         self.key = self.attrs.get('key', False)

#     def render(self, name, value, *args, **kwargs):
#         model = get_model('YOUR_APP_NAME', name)
#         if self.key:
#             text = str(
#                 model.objects.get(pk=value)) if value is not None and value != '' else '-----'
#         else:
#             text = value
#         html = '%s %s' % (
#             super(HiddenInputWithText, self).render(name, value, self.attrs), text)
#         return mark_safe(html)


class ReadOnlyForm(forms.ModelForm):

    """Base class for making a form readonly."""

    def __init__(self, *args, **kwargs):
        from django.utils.translation import ugettext as _
        from django.forms.widgets import Select
        super(ReadOnlyForm, self).__init__(*args, **kwargs)
        for f in self.fields:
            if f not in ['return_quantity', 'return_this_item', 'return_comments']:
                # self.fields[f].label = _(self.fields[f].label)
                # if isinstance(self.fields[f].widget, Select):
                #     self.fields[f].widget.attrs['disabled'] = 'disabled'
                # else:
                self.fields[f].widget.attrs['readonly'] = 'readonly'


class OrderItemForm(forms.ModelForm):
    return_quantity = forms.IntegerField(min_value=0, required=False)
    return_this_item = forms.BooleanField(required=False)
    # product = forms.CharField(widget=forms.TextInput)
    # order = forms.CharField(widget=forms.TextInput)

    # keep a copy of the tax class and percentage
    # tax_class =forms.CharField(widget=forms.TextInput)

    class Meta:
        fields = '__all__'
        model = OrderItem
        widgets = {
            # 'id': forms.HiddenInput(),
            #            'created': forms.HiddenInput(),
            #            'modified': forms.HiddenInput(),
            #            'product': forms.HiddenInput(),
            #            'quantity': forms.HiddenInput(),
            #            'price_excl_tax': forms.HiddenInput(),
            #            'order': forms.HiddenInput(),
            #            'tax_class': forms.HiddenInput(),
            #            'tax_class_percent': forms.HiddenInput(),
            #            'weight_in_grams': forms.HiddenInput(),
            u'id': forms.HiddenInput(),
            'created': forms.HiddenInput(),
            'modified': forms.HiddenInput(),
            'title': forms.HiddenInput(),
            'vendor_product': forms.HiddenInput(),
            'quantity': forms.HiddenInput(),
            'price_excl_tax': forms.HiddenInput(),
            'discount_percent': forms.HiddenInput(),
            'discounted_price': forms.HiddenInput(),
            'order': forms.HiddenInput(),
            'tax_class': forms.HiddenInput(),
            'tax_class_title': forms.HiddenInput(),
            'tax_class_percent': forms.HiddenInput(),
            'price': forms.HiddenInput(),
            'weight_in_grams': forms.HiddenInput(),
            'total_weight_in_grams': forms.HiddenInput(),
            'tax_amount': forms.HiddenInput(),
            'item_total': forms.HiddenInput(),
            'universal_product_sku': forms.HiddenInput(),
            'vendor_sku': forms.HiddenInput(),

        }

    def clean(self):
        cleaned_data = super(OrderItemForm, self).clean()
        return_this_item = cleaned_data.get("return_this_item")

        if return_this_item:

            quantity = cleaned_data.get("quantity")
            return_quantity = cleaned_data.get("return_quantity")

            # print return_quantity

            if return_quantity is None or return_quantity == 0:
                self.add_error(
                    'return_quantity', "return quantity should be > 0.")
                # raise forms.ValidationError(
                #     "return quantity should be > 0."
                # )
            if return_quantity > quantity:
                self.add_error(
                    'return_quantity', "return quantity cant be > order quantity.")
                # raise forms.ValidationError(
                #     "return quantity cant be > order quantity."
                # )


OrderItemFormSet = modelformset_factory(OrderItem, form=OrderItemForm, extra=0)


class OrderReturnForm(forms.ModelForm):
    return_comments = forms.CharField(max_length=255, widget=forms.Textarea, required=False
                                      )
    # shipping_state = forms.CharField(widget=forms.TextInput)
    # billing_state = forms.CharField(widget=forms.TextInput)
    # status = forms.CharField(widget=forms.TextInput)
    # payment_method = forms.CharField(widget=forms.TextInput)
    # user = forms.CharField(widget=forms.TextInput)
    # transaction_id = models.CharField(max_length=20)
    # vendor = forms.CharField(widget=forms.TextInput)

    def __init__(self, *args, **kwargs):
        super(OrderReturnForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset('',
                     'return_comments',
                     u'id',
                     'created',
                     'modified',
                     'email',
                     'phone',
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
                     'order_date',
                     'status',
                     'ip_address',
                     'user',
                     'transaction_id',
                     'vendor',
                     'payment_method',
                     'cash_on_delivery_percent',
                     'cash_on_delivery_charges',
                     'shipping_charges_slab_from_gms',
                     'shipping_charges_slab_to_gms',
                     'shipping_charges',
                     ),

            ButtonHolder(
                Submit('submit', 'Submit', )
            )
        )

    class Meta:
        model = Order
        widgets = {
            'id': forms.HiddenInput(),
            'created': forms.HiddenInput(),
            'modified': forms.HiddenInput(),
            'email': forms.HiddenInput(),
            'phone': forms.HiddenInput(),
            'shipping_name': forms.HiddenInput(),
            'shipping_address_1': forms.HiddenInput(),
            'shipping_address_2': forms.HiddenInput(),
            'shipping_city': forms.HiddenInput(),
            'shipping_city2': forms.HiddenInput(),
            'shipping_state': forms.HiddenInput(),
            'shipping_country': forms.HiddenInput(),
            'shipping_zip': forms.HiddenInput(),
            'billing_name': forms.HiddenInput(),
            'billing_address_1': forms.HiddenInput(),
            'billing_address_2': forms.HiddenInput(),
            'billing_city': forms.HiddenInput(),
            'billing_city2': forms.HiddenInput(),
            'billing_state': forms.HiddenInput(),
            'billing_country': forms.HiddenInput(),
            'billing_zip': forms.HiddenInput(),
            'order_date': forms.HiddenInput(),
            'status': forms.HiddenInput(),
            'ip_address': forms.HiddenInput(),
            'user': forms.HiddenInput(),
            'transaction_id': forms.HiddenInput(),
            'vendor': forms.HiddenInput(),
            'payment_method': forms.HiddenInput(),
            'cash_on_delivery_percent': forms.HiddenInput(),
            'cash_on_delivery_charges': forms.HiddenInput(),
            'shipping_charges_slab_from_gms': forms.HiddenInput(),
            'shipping_charges_slab_to_gms': forms.HiddenInput(),
            'shipping_charges': forms.HiddenInput(), }

        exclude = ('transaction_id',
                   'delivery_option',
                   'delivery_option_percent',
                   'delivery_option_charges', )


class SearchOrderForm(forms.Form):
    # TODO: Define form fields here

    order_date_from = forms.DateField(required=False)
    order_date_to = forms.DateField(required=False)

    vendor = forms.ModelChoiceField(queryset=Vendor.objects.all(), empty_label="(Nothing)", required=False)

    # def __init__(self, *args, **kwargs):
    #     super(SearchOrderForm, self).__init__(*args, **kwargs)
    #     self.helper = FormHelper()
    #     self.helper.form_tag = True
    #     self.helper.layout = Layout(
    #         Div( 'order_date_from',
    #             'order_date_to',
    #             'vendor',
    #          ),

    #         ButtonHolder(
    #             Submit('submit', 'Search', )
    #         )
    #     )


class OrderReturn2Form(forms.ModelForm):
    account_no = forms.CharField(required=False)
    bank = forms.CharField(required=False)
    branch_name = forms.CharField(required=False)
    ifsc_code = forms.CharField(required=False)
    return_amount_total = forms.CharField(required=False)
    def __init__(self, *args, **kwargs):
        self.refund_opt=None
        if 'refund_opt' in kwargs:
            self.refund_opt=kwargs.pop("refund_opt")
        super(OrderReturn2Form, self).__init__(*args, **kwargs)
        self.fields['reason'].required = True
        self.fields['comments'].required = True
        self.fields['return_amount_total'].widget.attrs['readonly'] = True


    class Meta:
        model = OrderReturn
        fields = (
            'comments',
            'reason',
            'account_no',
            'bank',
            'branch_name',
            'ifsc_code',
            'return_amount_total',
            # 'vendor',
            # 'customer',
            # 'order',
            # 'status',
        )

        widgets = {'comments': forms.Textarea(attrs={'rows':4}), }

    def clean(self):
        cleaned_data = super(OrderReturn2Form, self).clean()
        if self.refund_opt == 'bank_transfer':
            account_no=cleaned_data.get("account_no")
            bank = cleaned_data.get("bank")
            branch_name = cleaned_data.get("branch_name")
            ifsc_code = cleaned_data.get("ifsc_code")
            if not account_no:
                self.add_error(
                    'account_no', "enter account no")
            if not bank:
                self.add_error(
                    'bank', "enter bank name")
            if not branch_name:
                self.add_error(
                    'branch_name', "enter branch name")
            if not ifsc_code:
                self.add_error(
                    'ifsc_code', "enter ifsc code")


class OrderReturn3Form(forms.ModelForm):
    return_amount_total = forms.DecimalField(required=False)
    return_entire_order = forms.BooleanField(initial=False,required=False)
    def __init__(self, *args, **kwargs):
        # self.refund_opt=None
        # if 'refund_opt' in kwargs:
        #     self.refund_opt=kwargs.pop("refund_opt")
        super(OrderReturn3Form, self).__init__(*args, **kwargs)
        self.fields['reason'].required = True
        self.fields['comments'].required = False
        self.fields['return_entire_order'].label='Return All Order Items'
        self.fields['return_amount_total'].widget.attrs['readonly'] = True


    class Meta:
        model = OrderReturn
        fields = (
            'comments',
            'reason',
            'return_amount_total',
            'return_entire_order',
            # 'vendor',
            # 'customer',
            # 'order',
            # 'status',
        )

        widgets = {'comments': forms.Textarea(), }

    # def clean(self):
    #     cleaned_data = super(OrderReturn2Form, self).clean()
    #     if self.refund_opt == 'bank_transfer':
    #         account_no=cleaned_data.get("account_no")
    #         bank = cleaned_data.get("bank")
    #         branch_name = cleaned_data.get("branch_name")
    #         ifsc_code = cleaned_data.get("ifsc_code")
    #         if not account_no:
    #             self.add_error(
    #                 'account_no', "enter account no")
    #         if not bank:
    #             self.add_error(
    #                 'bank', "enter bank name")
    #         if not branch_name:
    #             self.add_error(
    #                 'branch_name', "enter branch name")
    #         if not ifsc_code:
    #             self.add_error(
    #                 'ifsc_code', "enter ifsc code")


RETURN_ITEM_OPTIONS = ((None, '-----------'),('return', 'Return Item'),)


class OrderReturnItemForm(forms.ModelForm):
    vendor_product_name = forms.CharField(required=False)
    quantity_to_return = forms.IntegerField(required=False,initial=0,min_value=0)
    # return_this_item = forms.BooleanField(required=False)
    item_total = forms.DecimalField(required=False)
    actual_order_quantity = forms.DecimalField(required=False)
    order_item_id = forms.DecimalField(required=False)
    refund_amount = forms.CharField(widget=forms.TextInput(attrs={'class': "refund_amount",'type': "hidden"}))
    image = forms.ImageField(required=False)
    image1 = forms.ImageField(required=False)
    image2 = forms.ImageField(required=False)
    image3 = forms.ImageField(required=False)
    image4 = forms.ImageField(required=False)
    images = forms.FileField(widget=forms.ClearableFileInput(attrs={'multiple': True}))

    def __init__(self, *args, **kwargs):
        super(OrderReturnItemForm, self).__init__(*args, **kwargs)
        self.fields['refund_amt'].widget=forms.HiddenInput()
        self.fields['images'].required=False
        self.fields['refund_amt'].required=False
        if settings.ECOMM_COUNTRY == "UK":
            self.fields['refund_opt'].widget=forms.HiddenInput()
            self.fields['refund_amount'].required=False
            self.fields['return_opt'] = forms.ChoiceField(choices=RETURN_ITEM_OPTIONS,required=False,)
            self.fields['image'].label='Image 1'
            self.fields['image1'].label='Image 2'
            self.fields['image2'].label='Image 3'
            self.fields['image3'].label='Image 4'
            self.fields['image4'].label='Image 5'
            self.fields['return_opt'].initial='return'


    class Meta:
        model = OrderReturnItem
        fields = (
            'vendor_product_name',
            'vendor_product',
            'actual_order_quantity',
            'quantity',
            'refund_amount',
            'refund_amt',
            'image',
            'image1',
            'image2',
            'image3',
            'image4',
            'images',

            'quantity_to_return',
            # 'return_this_item',

            'return_opt',
            'refund_opt',
            'order_item_id',

        )
        widgets = {'return_opt': forms.Select() }
        widgets = {'refund_opt': forms.Select() }

    # def clean(self):
    #     cleaned_data = super(OrderReturnItemForm, self).clean()
    #     vendor_product=cleaned_data.get("vendor_product")
    #     if vendor_product:
    #         quantity = cleaned_data.get("quantity")
    #         quantity_to_return = cleaned_data.get("quantity_to_return")

    #         # print quantity_to_return

    #         if quantity_to_return is None or quantity_to_return == 0:
    #             self.add_error(
    #                 'quantity_to_return', "return quantity should be > 0.")
    #             # raise forms.ValidationError(
    #             #     "return quantity should be > 0."
    #             # )
    #         if quantity_to_return > quantity:
    #             self.add_error(
    #                 'quantity_to_return', "return quantity cant be > order quantity.")
    #             # raise forms.ValidationError(
    #             #     "return quantity cant be > order quantity."
    #             # )
    #         return_opt = cleaned_data.get("return_opt")
    #         if return_opt is None:
    #             self.add_error(
    #                 'return_opt', "select anyone")
    #             # raise forms.ValidationError(
    #             #     "return quantity should be > 0."
    #             # )
    #         refund_opt = cleaned_data.get("refund_opt")
    #         if return_opt == 'return':
    #             if refund_opt is None:
    #                 self.add_error(
    #                         'refund_opt', "select anyone")
    #                     # raise forms.ValidationError(
                    #     "return quantity should be > 0."
                    # )
            # if refund_opt == 'bank_transfer':
            #     account_no = cleaned_data.get("account_no")
            #     bank = cleaned_data.get("bank")
            #     branch_name = cleaned_data.get("branch_name")
            #     ifsc_code = cleaned_data.get("ifsc_code")
            #     if not account_no:
            #         self.add_error(
            #             'account_no', "enter account no")
            #         # raise forms.ValidationError(
            #     #     "return quantity should be > 0."
            #     # )
            #     if not bank:
            #         self.add_error(
            #             'bank', "enter bank name")
            #         # raise forms.ValidationError(
            #     #     "return quantity should be > 0."
            #     # )
            #     if not branch_name:
            #         self.add_error(
            #             'branch_name', "enter branch name")
            #         # raise forms.ValidationError(
            #     #     "return quantity should be > 0."
            #     # )
            #     if not ifsc_code:
            #         self.add_error(
            #             'ifsc_code', "enter ifsc code")
            #         # raise forms.ValidationError(
            #     #     "return quantity should be > 0."
            #     # )



OrderReturnItemFormSet = modelformset_factory(OrderReturnItem, form=OrderReturnItemForm, extra=0)



class OrderReturnItemForm1(forms.ModelForm):
    vendor_product_name = forms.CharField(required=False)
    quantity_to_return = forms.IntegerField(required=False,initial=0,min_value=0)
    # return_this_item = forms.BooleanField(required=False)
    item_total = forms.DecimalField(required=False)
    actual_order_quantity = forms.DecimalField(required=False)
    order_item_id = forms.DecimalField(required=False)
    refund_amount = forms.CharField(widget=forms.TextInput(attrs={'class': "refund_amount",'type': "hidden"}))
    
    def __init__(self, *args, **kwargs):
        super(OrderReturnItemForm1, self).__init__(*args, **kwargs)
        self.fields['refund_amt'].widget=forms.HiddenInput()
        # self.fields['images'].required=False
        if settings.ECOMM_COUNTRY == "UK":
            self.fields['refund_opt'].widget=forms.HiddenInput()
            self.fields['refund_amount'].required=False
            self.fields['quantity_to_return'].required=True
            # self.fields['refund_amount'].initial=
            self.fields['return_opt'] = forms.ChoiceField(choices=RETURN_ITEM_OPTIONS,required=False,)
       

    class Meta:
        model = OrderReturnItem
        fields = (
            'vendor_product_name',
            'vendor_product',
            'actual_order_quantity',
            'quantity',
            'refund_amount',
            'refund_amt',
            'quantity_to_return',
            # 'return_this_item',

            'return_opt',
            'refund_opt',
            'order_item_id',

        )
        widgets = {'return_opt': forms.Select() }
# class OrderReturnItemForm1(forms.ModelForm):
#     vendor_product_name = forms.CharField(required=False)
#     quantity_to_return = forms.IntegerField(required=False)
#     return_this_item = forms.BooleanField(required=False)

#     item_total = forms.DecimalField(required=False)

#     def __init__(self, *args, **kwargs):
#         super(OrderReturnItemForm1, self).__init__(*args, **kwargs)

#     class Meta:
#         model = OrderReturnItem
#         fields = (
#             'vendor_product_name',
#             'vendor_product',
#             'quantity',

#             'quantity_to_return',
#             'return_this_item',

#             # 'order_return',
#             # 'order',
#             # 'order_line',
#             # 'stock_record',

#         )

#     def clean(self):
#         cleaned_data = super(OrderReturnItemForm1, self).clean()
#         return_this_item = cleaned_data.get("return_this_item")

#         if return_this_item:

#             quantity = cleaned_data.get("quantity")
#             quantity_to_return = cleaned_data.get("quantity_to_return")

#             # print quantity_to_return

#             if quantity_to_return is None or quantity_to_return == 0:
#                 self.add_error(
#                     'quantity_to_return', "return quantity should be > 0.")
#                 # raise forms.ValidationError(
#                 #     "return quantity should be > 0."
#                 # )
#             if quantity_to_return > quantity:
#                 self.add_error(
#                     'quantity_to_return', "return quantity cant be > order quantity.")
#                 # raise forms.ValidationError(
#                 #     "return quantity cant be > order quantity."
#                 # )


# OrderReturnItemFormSet1 = modelformset_factory(OrderReturnItem, form=OrderReturnItemForm1, extra=0)


class CustCartUser(forms.Form):
    cart_user = forms.ModelChoiceField(queryset=UserProfile.objects.all())#.exclude(customer_cat=None))
    # cart_items = forms.CharField(max_length=255, required=False)
    # cart_text = forms.CharField(max_length=255, required=False)
    # quantity = forms.CharField(max_length=255, required=False)


class CustCartForm(forms.Form):
    vendor_product_name = forms.CharField(max_length=255, required=False)
    vendor_product_id = forms.CharField(max_length=255, required=False)
    quantity = forms.CharField(max_length=20, required=False, initial=1)
    price = forms.CharField(max_length=20, required=False)
    cart_item_id = forms.CharField(max_length=20, required=False)
    # shipping_price = forms.CharField(max_length=20, required=False, initial=0)

    def __init__(self, *args , **kwargs):
        super(CustCartForm, self).__init__(*args , **kwargs)

        self.fields['price'].widget.attrs['readonly'] = True

    # def clean(self):
    #     cleaned_data = super(CustCartForm, self).clean()
    #     vendor_product_id = cleaned_data.get("vendor_product_id")

    #     if vendor_product_id:

    #         quantity = cleaned_data.get("quantity")
    #         stock_qs=ProductStockSummary.objects.filter(vendor_product_id = vendor_product_id)
    #         if stock_qs.first().quantity < int(quantity):
    #             self.add_error(
    #                 'quantity', "out of stock")
    #             # raise forms.ValidationError(
    #             #     "return quantity should be > 0."
    #             # )
    #             return {'quantity':quantity,'vendor_product_id':vendor_product_id}
            # if return_quantity > quantity:
            #     self.add_error(
            #         'return_quantity', "return quantity cant be > order quantity.")
                # raise forms.ValidationError(
                #     "return quantity cant be > order quantity."
                # )
        # self.fields['shipping_price'].widget.attrs['readonly'] = True
CustCartFormset = forms.formset_factory(CustCartForm, extra=1)


class CustomerCartDescForm(forms.ModelForm):
    class Meta:
        model = CustomerCartDesc
        fields = (

            'cart_text',
        )

        widgets = {'cart_text': forms.Textarea(attrs={'cols': 80, 'rows': 10}), }

class CustomerCartItemForm(forms.Form):
    item = forms.CharField(max_length=255, required=False)
    quantity = forms.IntegerField(required=False)

    item_id = forms.CharField(max_length=20, required=False)
    def __init__(self, *args, **kwargs):
        super(CustomerCartItemForm, self).__init__(*args, **kwargs)
        self.fields['item_id'].widget=forms.HiddenInput()


class ExampleFormSetHelper(FormHelper):
    def __init__(self, *args, **kwargs):
        super(ExampleFormSetHelper, self).__init__(*args, **kwargs)
        self.form_tag = False
        self.template = 'bootstrap3/table_inline_formset.html'

CustomerCartItemFormSet = forms.formset_factory(CustomerCartItemForm, extra=10)


class UserMobilPhoneAsUsernameForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('username', )

    def clean(self):
        cleaned_data = super(UserMobilPhoneAsUsernameForm, self).clean()
        username = cleaned_data.get('username')
        if username:
            try:
                User.objects.get(username=username)
                raise forms.ValidationError('Mobile number already in use')
            except User.DoesNotExist:
                pass

        return self.cleaned_data


class UserFirstNameLastNameForm(forms.ModelForm):
    first_name = forms.CharField(max_length=30, required=True,widget= forms.TextInput
                           (attrs={'placeholder':'Enter your first name'}))
    last_name = forms.CharField(max_length=30, required=True,widget= forms.TextInput
                           (attrs={'placeholder':'Enter your Last name'}))

    class Meta:
        model = User
        fields = ('first_name', 'last_name')

    def __init__(self, *args, **kwargs):
        super(UserFirstNameLastNameForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div(
                Div(Field('first_name', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                Div(Field('last_name', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                css_class='small d-span4'
            )
        )


class UserEmailForm(forms.ModelForm):
    email = forms.EmailField(required=True)
    email_2 = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('email', 'email_2')

    def save(self, commit=True):
        instance = super(UserEmailForm, self).save(commit=False)

        if commit:
            if settings.ECOMM_COUNTRY == "UK":
                self.instance.username = instance.email
                    # user.save()
            instance.save()
            user_profile = UserProfile.objects.get(user=self.instance)
            user_profile.email = instance.email
            user_profile.save()

        return instance

    def clean_email(self):
        email = self.cleaned_data['email']
        if not email:
            raise forms.ValidationError('This is a required field !')
        if self.instance.pk:
            try:
                User.objects.exclude(id=self.instance.pk).get(email=email)
                raise forms.ValidationError('Another account using this new e-mail id !')
            except User.MultipleObjectsReturned:
                raise forms.ValidationError('Another account using this e-mail id !')
            except User.DoesNotExist:
                pass
        return self.cleaned_data['email']

    def clean_email_2(self):
        email = self.cleaned_data.get('email')
        email_2 = self.cleaned_data.get('email_2')
        if not email_2:
            raise forms.ValidationError('Re-enter e-mail required !')
        elif email != email_2:
            raise forms.ValidationError('Re-enter e-mail must same as new e-mail.')

        return self.cleaned_data['email_2']


class UserProfileDoctorRegistrationNumberForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ('is_doctor', 'doctor_registration_no')

    def __init__(self, *args, **kwargs):
        super(UserProfileDoctorRegistrationNumberForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div(
                Div(Field('is_doctor', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                Div(Field('doctor_registration_no', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                css_class='small d-span4'
            )
        )

    def clean_doctor_registration_no(self):
        is_doctor = self.cleaned_data['is_doctor']
        doctor_registration_no = self.cleaned_data['doctor_registration_no']
        if is_doctor and not doctor_registration_no:
            raise forms.ValidationError('Doctor Registration Number required !')

        return self.cleaned_data['doctor_registration_no']


class UserProfileDoctorGSTForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ('registered_under_gst', 'gst_no')
        if settings.ECOMM_COUNTRY == "UK":
            labels = {
            'registered_under_gst': 'Registration Under VAT:',
            'gst_no': 'VAT No:',
        }

    def __init__(self, *args, **kwargs):
        super(UserProfileDoctorGSTForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div(
                Div(Field('registered_under_gst', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                Div(Field('gst_no', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                css_class='small d-span4'
            )
        )

    def clean_gst_no(self):
        registered_under_gst = self.cleaned_data.get('registered_under_gst', None)
        gst_no = self.cleaned_data.get('gst_no', None)
        if registered_under_gst:
            if not gst_no:
                if settings.ECOMM_COUNTRY == "UK":
                    raise forms.ValidationError('VAT number required !')
                else:
                    raise forms.ValidationError('GST number required !')

        return self.cleaned_data['gst_no']


class UserPasswordChangeForm(PasswordChangeForm):
    class Meta:
        model = User
        fields = ('old_password', 'new_password1', 'new_password2')
        labels = {
            'old_password': 'Current Password:',
            'new_password1': 'New password:',
            'new_password2': 'Re-enter new password:'
        }

    def __init__(self, *args, **kwargs):
        super(UserPasswordChangeForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div(
                Div(Field('old_password', css_class='d-input-text'),
                    css_class='d-row d-spacing-large'),
                Div(Field('new_password1', css_class='d-input-text'),
                    css_class='d-row d-spacing-large'),
                Div(Field('new_password2', css_class='d-input-text'),
                    css_class='d-row d-spacing-large'),
                css_class='small d-span4'
            )
        )


class UserProfileShippingAddressForm(forms.ModelForm):
    shipping_country = forms.ChoiceField(choices=[], widget=forms.Select)

    class Meta:
        model = UserProfile
        fields = (
            'shipping_name',
            'shipping_address_1',
            'shipping_address_2',
            'shipping_city2',
            'shipping_state',
            'shipping_country',
            'shipping_zip'
        )
        labels = {
            'shipping_name': 'Full name',
            'shipping_address_1': 'Street Address',
            'shipping_address_2': '',
            'shipping_city2': 'City',
            'shipping_state': 'State',
            'shipping_country': 'Country/Region',
            'shipping_zip': 'Pincode'
        }

    def __init__(self, *args, **kwargs):
        super(UserProfileShippingAddressForm, self).__init__(*args, **kwargs)

        country_qs = Country.objects.all()
        country_list = [(country.iso_code, country) for country in country_qs]
        self.fields['shipping_country'].choices=country_list

        self.helper = FormHelper()
        self.helper.form_tag = False
        
        self.helper.layout = Layout(
            HTML('<h2 class="d-spacing-none">Edit your shipping address</h2>'),
            Div(
                Div(
                    Div(Field('shipping_country', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                    Div(Field('shipping_name', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                    Div(Field('shipping_zip', css_class='d-input-text', maxlength='6',
                              placeholder='6 digits [0-9] pincode'), css_class='d-row d-spacing-large'),
                    Div(Field('shipping_address_1', css_class='d-input-text',
                              placeholder='Flat / House No. / Floor / Building'), css_class='d-row d-spacing-large'),
                    Div(Field('shipping_address_2', css_class='d-input-text', placeholder='Colony / Street / Locality'),
                        css_class='d-row d-spacing-large'),
                    Div(Field('shipping_city2', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                    Div(Field('shipping_state', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                    css_class='d-input-text-group d-spacing-medium d-spacing-top-medium'
                ),
                css_class='small d-row'
            )
        )

    def save(self, commit=True):
        instance = super(UserProfileShippingAddressForm, self).save(commit=False)

        if commit:
            instance.save()
            s_zipcode = instance.shipping_zip

            zipcode = ZipCode.objects.get(zipcode=s_zipcode)

            if zipcode:
                instance.shipping_city = zipcode.city
                instance.shipping_city2 = zipcode.city.name
                instance.shipping_state = zipcode.state
                instance.shipping_country = zipcode.country.name
                instance.save()

        return instance

    def clean(self):
        cleaned_data = super(UserProfileShippingAddressForm, self).clean()
        shipping_name = cleaned_data.get('shipping_name')
        shipping_address_1 = cleaned_data.get('shipping_address_1')
        shipping_address_2 = cleaned_data.get('shipping_address_2')
        shipping_city2 = cleaned_data.get('shipping_city2')
        shipping_state = cleaned_data.get('shipping_state')
        shipping_country = cleaned_data.get('shipping_country')
        shipping_zip = cleaned_data.get('shipping_zip')

        is_errors = False
        if not shipping_name:
            self.add_error('shipping_name', '! Please enter a name.')
            is_errors = True
        if not shipping_address_1:
            self.add_error('shipping_address_1', '! Please enter at least one address line.')
            is_errors = True
        if not shipping_city2:
            self.add_error('shipping_city2', '! Please enter a city.')
            is_errors = True
        if not shipping_state:
            self.add_error('shipping_state', '! Please enter a state, region or province.')
            is_errors = True
        if not shipping_zip:
            self.add_error('shipping_zip', '! Please enter a pincode.')
            is_errors = True

        if is_errors:
            return self.cleaned_data

        if not ZipCode.objects.filter(zipcode=shipping_zip).exists():
            self.add_error('shipping_zip', '! Please enter a valid 6 digit pincode.')
        else:
            zipcode = ZipCode.objects.get(zipcode=shipping_zip)
            if shipping_state != zipcode.state:
                self.add_error('shipping_zip', '! Please enter a valid 6 digit pincode.')

        return self.cleaned_data


class UserProfileBillingAddressForm(forms.ModelForm):
    billing_country = forms.ChoiceField(choices=[], widget=forms.Select)

    class Meta:
        model = UserProfile
        fields = (
            'billing_name',
            'billing_address_1',
            'billing_address_2',
            'billing_city2',
            'billing_state',
            'billing_country',
            'billing_zip',
        )
        labels = {
            'billing_name': 'Full name',
            'billing_address_1': 'Street Address',
            'billing_address_2': '',
            'billing_city2': 'City',
            'billing_state': 'State',
            'billing_country': 'Country/Region',
            'billing_zip': 'Pincode'
        }

    def __init__(self, *args, **kwargs):
        super(UserProfileBillingAddressForm, self).__init__(*args, **kwargs)



        country_qs = Country.objects.all()
        country_list = [(country.iso_code, country) for country in country_qs]
        self.fields['billing_country'].choices=country_list

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            HTML('<h2 class="d-spacing-none">Edit your billing address</h2>'),
            Div(
                Div(
                    Div(Field('billing_country', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                    Div(Field('billing_name', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                    Div(Field('billing_zip', css_class='d-input-text', maxlength='6',
                              placeholder='6 digits [0-9] pincode'), css_class='d-row d-spacing-large'),
                    Div(Field('billing_address_1', css_class='d-input-text',
                              placeholder='Flat / House No. / Floor / Building'), css_class='d-row d-spacing-large'),
                    Div(Field('billing_address_2', css_class='d-input-text', placeholder='Colony / Street / Locality'),
                        css_class='d-row d-spacing-large'),
                    Div(Field('billing_city2', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                    Div(Field('billing_state', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                    css_class='d-input-text-group d-spacing-medium d-spacing-top-medium'
                ),
                css_class='small d-row'
            )
        )

    def save(self, commit=True):
        instance = super(UserProfileBillingAddressForm, self).save(commit=False)

        if commit:
            instance.save()
            b_zipcode = instance.billing_zip

            zipcode = ZipCode.objects.get(zipcode=b_zipcode)

            if zipcode:
                instance.billing_city = zipcode.city
                instance.billing_city2 = zipcode.city.name
                instance.billing_state = zipcode.state
                instance.billing_country = zipcode.country.name
                instance.save()

        return instance

    def clean(self):
        cleaned_data = super(UserProfileBillingAddressForm, self).clean()
        billing_name = cleaned_data.get('billing_name')
        billing_address_1 = cleaned_data.get('billing_address_1')
        billing_address_2 = cleaned_data.get('billing_address_2')
        billing_city2 = cleaned_data.get('billing_city2')
        billing_state = cleaned_data.get('billing_state')
        billing_country = cleaned_data.get('billing_country')
        billing_zip = cleaned_data.get('billing_zip')

        is_errors = False

        if not billing_name:
            self.add_error('billing_name', '! Please enter a name.')
            is_errors = True
        if not billing_address_1:
            self.add_error('billing_address_1', '! Please enter at least one address line.')
            is_errors = True
        if not billing_city2:
            self.add_error('billing_city2', '! Please enter a city.')
            is_errors = True
        if not billing_state:
            self.add_error('billing_state', '! Please enter a state, region or province.')
            is_errors = True
        if not billing_zip:
            self.add_error('billing_zip', '! Please enter a pincode.')
            is_errors = True

        if is_errors:
            return self.cleaned_data

        if not ZipCode.objects.filter(zipcode=billing_zip).exists():
            self.add_error('billing_zip', '! Please enter a valid 6 digit pincode.')
        else:
            zipcode = ZipCode.objects.get(zipcode=billing_zip)
            if billing_state != zipcode.state:
                self.add_error('billing_zip', '! Please enter a valid 6 digit pincode.')

        return self.cleaned_data


class RefundForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.refund_opt=None
        if 'refund_opt' in kwargs:
            self.refund_opt=kwargs.pop("refund_opt")
        super(RefundForm, self).__init__(*args, **kwargs)
        # self.fields['refund'].required = True
        # self.fields['account_no'].required = False
        # self.fields['bank'].required = False
        # self.fields['branch_name'].required = False
        # self.fields['ifsc_code'].required = False
        # if self.initial and 'order' in self.initial:
        #     self.fields['order'].required = self.initial.get('order')

    class Meta:
        model = Refund
        fields = (
            'account_no',
            'bank',
            'branch_name',
            'ifsc_code',
        )


    def clean(self):
        cleaned_data = super(RefundForm, self).clean()
        if self.refund_opt == 'bank_transfer':
            account_no=cleaned_data.get("account_no")
            bank = cleaned_data.get("bank")
            branch_name = cleaned_data.get("branch_name")
            ifsc_code = cleaned_data.get("ifsc_code")
            if not account_no:
                self.add_error(
                    'account_no', "enter account no")
            if not bank:
                self.add_error(
                    'bank', "enter bank name")
            if not branch_name:
                self.add_error(
                    'branch_name', "enter branch name")
            if not ifsc_code:
                self.add_error(
                    'ifsc_code', "enter ifsc code")



class OrderCancelStatusUpdateForm(forms.ModelForm):
    class Meta:
        model = OrderCancel
        fields = (
            u'id',
            'cancel_status',
        )

        widgets = {
            'id': forms.HiddenInput(),
            'cancel_status': forms.RadioSelect(),
        }

    def __init__(self, *args, **kwargs):
        super(OrderCancelStatusUpdateForm, self).__init__(*args, **kwargs)

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div('cancel_status', css_class='col-md-4'),

        )


class OrderCancel3Form(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(OrderCancel3Form, self).__init__(*args, **kwargs)
        # self.fields['refund'].required = True
        self.fields['reason'].required = True
        if self.initial and 'order' in self.initial:
            self.fields['order'].required = self.initial.get('order')
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div('reason', css_class='col-md-12'),
        )

    class Meta:
        model = OrderCancel
        fields = (

            'reason',
            # 'vendor',
            # 'customer',
            'order',
            # 'status',
        )

        widgets = {'reason': forms.Textarea(attrs={'rows':2}),
         }

class OrderCancel2Form(forms.ModelForm):
    return_amount_total = forms.CharField(required=False)
    def __init__(self, *args, **kwargs):
        super(OrderCancel2Form, self).__init__(*args, **kwargs)
        # self.fields['refund'].required = True
        self.fields['reason'].required = True
        self.fields['refund_opt'].required = True
        self.fields['return_amount_total'].widget.attrs['readonly'] = True
        if self.initial and 'order' in self.initial:
            self.fields['order'].required = self.initial.get('order')

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div('refund_opt', css_class='col-md-4'),
        )

    class Meta:
        model = OrderCancel
        fields = (

            'refund_opt',
            'reason',
            'order',
            'return_amount_total',
        )

        widgets = {'reason': forms.Textarea(),
        'refund_opt': forms.Select(),
         }

class OrderCancelItemForm(forms.Form):
    reason = forms.CharField(widget=forms.Textarea(attrs={'rows':2}),required=True)

    def __init__(self, *args, **kwargs):
        super(OrderCancelItemForm, self).__init__(*args, **kwargs)
        # self.fields['refund'].required = True
        # self.fields['reason'].required = True
        # self.fields['refund_opt'].required = True
        # self.fields['return_amount_total'].widget.attrs['readonly'] = True
        # if self.initial and 'order' in self.initial:
        #     self.fields['order'].required = self.initial.get('order')

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div('reason', css_class='col-md-4'),
        )

    # class Meta:
    #     model = OrderCancelItem
    #     fields = (
    #         'reason',
    #         # 'order',
    #     )

    #     widgets = {'reason': forms.Textarea(),
    #      }

class UserProfileAddressForm(forms.ModelForm):
    user_profile = forms.CharField(required=False)
    country = forms.ChoiceField(choices=[], widget=forms.Select)

    def __init__(self, *args, **kwargs):
        super(UserProfileAddressForm, self).__init__(*args, **kwargs)

        country_qs = Country.objects.all()
        country_list = [(country.name, country) for country in country_qs]

        self.fields['country'].choices=country_list

        if self.initial and 'user' in self.initial:
            self.fields['user_profile'].initial = self.initial.get('user')
        self.fields['user_profile'].widget = forms.HiddenInput()
        self.fields['state'].required = True
        self.fields['city'].required = True
        # self.fields['address_type'].required = True
        self.fields['name'].required = True
        self.fields['phone_no'].required = True
        self.fields['pincode'].required = True
        self.fields['address_1'].required = True
        self.fields['address_2'].required = False
        self.helper = FormHelper()
        self.helper.form_tag = False
        if ECOMM_COUNTRY=='UK':
            self.fields['county'].required = False
            self.fields['city_name'].required = False
            self.fields['city'].required = False
            self.fields['state'].required = False

            self.fields['city_name'].label = "Town"
            self.fields['pincode'].label = "Postcode"
            self.fields['country'].initial= 'UK'

             
            self.helper.layout = Layout(
                HTML('<h2 class="d-spacing-none">Add New Address</h2>'),
                Div(
                    Div(
                        Div(Field('country', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                        # Div(Field('address_type', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                        Div(Field('name', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                        Div(Field('phone_no', css_class='d-input-text',maxlength='10',), css_class='d-row d-spacing-large'),
                        Div(Field('pincode', css_class='d-input-text', maxlength='8',
                                  placeholder='Enter Postcode'), css_class='d-row d-spacing-large'),
                        Div(Field('address_1', css_class='d-input-text',
                                  placeholder='Flat / House No. / Floor / Building'), css_class='d-row d-spacing-large'),
                        Div(Field('address_2', css_class='d-input-text', placeholder='Colony / Street / Locality'),
                            css_class='d-row d-spacing-large'),
                        Div(Field('city_name', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                        Div(Field('county', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                        css_class='d-input-text-group d-spacing-medium d-spacing-top-medium'
                    ),
                        Div(Field('user_profile')),
                    css_class='font_size_14 d-row'
                )
            )
        else:   
            self.helper.layout = Layout(
                HTML('<h2 class="d-spacing-none">Edit Address</h2>'),
                Div(
                    Div(
                        Div(Field('country', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                        # Div(Field('address_type', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                        Div(Field('name', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                        Div(Field('phone_no', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                        Div(Field('pincode', css_class='d-input-text', maxlength='6',
                                  placeholder='6 digits [0-9] pincode'), css_class='d-row d-spacing-large'),
                        Div(Field('address_1', css_class='d-input-text',
                                  placeholder='Flat / House No. / Floor / Building'), css_class='d-row d-spacing-large'),
                        Div(Field('address_2', css_class='d-input-text', placeholder='Colony / Street / Locality'),
                             css_class='d-row d-spacing-large'),
                        Div(Field('city', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                        Div(Field('state', css_class='d-input-text'), css_class='d-row d-spacing-large'),
                        css_class='d-input-text-group d-spacing-medium d-spacing-top-medium'
                    ),
                        Div(Field('user_profile')),
                    css_class='font_size_14 d-row'
                )
            )
    class Meta:
        model = UserAddress
        fields = (
            # 'user_name',
            'country',
            'address_type',
            'name',
            'phone_no',
            'address_1',
            'address_2',
            'city',
            'state',
            'pincode',
            'county',
            'city_name'


                )

    # def clean(self):
    #     cleaned_data = super(UserProfileAddressForm, self).clean()
    #     state = cleaned_data.get('state')
    #     pincode = cleaned_data.get('pincode')


    #     if not ZipCode.objects.filter(zipcode=pincode).exists():
    #         # r = requests.get('api.postcodes.io/postcodes/pincode/validate')
    #         # r.status_code
    #         # r.headers['content-type']
    #         # r.encoding
    #         # r.text
    #         # r.json()
    #         self.add_error('pincode', 'Please enter a valid 6 digit pincode.')
    #     else:
    #         pincode = ZipCode.objects.get(zipcode=pincode)
    #         if state != pincode.state:
    #             self.add_error('pincode', 'Please enter a valid 6 digit pincode.')
    #     return self.cleaned_data
    def clean_phone_no(self):
        if settings.ECOMM_COUNTRY == "UK":
            phone = self.cleaned_data['phone_no']
            country_code = '+44'
            country_name = 'GB'

            if not phone.startswith(country_code):
                phone_with_country_code = country_code + phone
            else:
                phone=phone
            try:
                z = phonenumbers.parse(phone, country_name)  # phone number must include country code (e.g India '+91')
                if phonenumbers.is_possible_number(z) and phonenumbers.is_valid_number(z):
                    return self.cleaned_data['phone_no']
                else:
                    # self.add_error('phone', 'This number is not valid!')
                    raise forms.ValidationError('This number is not valid')
            except NumberParseException as e:
                raise forms.ValidationError('This number is not valid')
                # self.add_error('phone', 'This number is not valid!')
                
        else:
            return self.cleaned_data['phone_no']

    def clean_pincode(self):
        import requests
        data = self.cleaned_data['pincode']
        if not data:
            self.add_error('data','This field is required')
        if ECOMM_COUNTRY == 'UK':
            r = requests.get('https://api.postcodes.io/postcodes/%s/validate' % (data,))
            print(r.json())
            is_valid = r.json().get('result')
            if not is_valid:
                raise forms.ValidationError("Invalid Postcode")
        return data

class ContactForm(forms.Form):
    postcode = forms.CharField(max_length=10)
    
    def __init__(self, *args, **kwargs):
        super(ContactForm, self).__init__(*args, **kwargs)

    def clean(self):
        import requests
        postcode = self.cleaned_data.get('postcode')
        if settings.ECOMM_COUNTRY == 'UK':
            if not postcode:
                self.add_error('postcode','This field is required')
            r = requests.get('https://api.postcodes.io/postcodes/%s/validate' % (postcode,))
            print(r.json())
            is_valid = r.json().get('result')
            if not is_valid:
                raise forms.ValidationError("Invalid Postcode")
        return postcode
       


class ProductSubscribe(forms.Form):

    DAILY = 'daily'
    WEEKLY = 'weekly'
    CUSTOM_DAY = 'custom_day'
    FORTNIGHTLY = 'fortnightly'
    MONTHLY = 'monthly'

    FREQUENCY = (
        ('----------',"----------"),
        (DAILY,"Daily"),
        (WEEKLY ,"Weekly"),
        (CUSTOM_DAY ,"Custom weeksdays"),
        (MONTHLY ,"Monthly"),
        (FORTNIGHTLY ,"Fortnightly"),
        # (Multiple_Days ,"Multiple Days"),
        )
    WEEKS = (
        ("----------" ,"----------"),
        ("Sun" ,"Sunday"),
        ("Mon" ,"Monday"),
        ("Tue" ,"Tuesday"),
        ("Wed" ,"Wednesday"),
        ("Thu" ,"Thursday"),
        ("Fri" ,"Friday"),
        ("Sat" ,"Saturday")
        )
    product = forms.ModelChoiceField(queryset=Product.objects.all())
    package = forms.ModelChoiceField(queryset=Package.objects.all())
    qty = forms.IntegerField(min_value=0,max_value=12, required=False)
    frequency = forms.ChoiceField(choices = FREQUENCY)
    ondate = forms.DateField(required=False)
    startdate = forms.DateTimeField(required=False)
    enddate = forms.DateTimeField(required=False)
    weekdays = forms.ChoiceField(choices = WEEKS)
    active = forms.BooleanField(required=False)



    def __init__(self, *args, **kwargs):
        super(ProductSubscribe, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.fields['product'].label = ""
        self.fields['qty'].label = "Qty"
        self.fields['frequency'].label = "Frequency"
        self.fields['ondate'].label = "Ondate"
        self.fields['startdate'].label = "Start Time"
        self.fields['enddate'].label = "End Time"
        self.fields['weekdays'].label = "Weekdays"
        self.fields['active'].label = "Active"
        self.helper.form_tag = False
        self.helper.layout = Layout(

            Div(

                Div('product', css_class="col-md-6"),

                css_class='row'
            ),
            Div(

                Div('qty', css_class="col-md-6"),

                css_class='row'
            ),
            Div(

                Div('frequency', css_class="col-md-6"),

                css_class='row'
            ),
            Div(

                Div('ondate', css_class="col-md-6"),

                css_class='row'
            ),
            Div(

                Div('startdate', css_class="col-md-6"),

                css_class='row'
            ),
            
            Div(

                Div('enddate', css_class="col-md-6"),

                css_class='row'
            ),
            Div(

                Div('weekdays', css_class="col-md-6"),

                css_class='row'
            ),
            Div(

                Div('active', css_class="col-md-6"),

                css_class='row'
            ),

        )



class SubscriptionForm(forms.ModelForm):
    def __init__(self,*args,**kwargs):
        super(SubscriptionForm,self).__init__(*args,**kwargs)
        self.helper = FormHelper()
        self.helper.from_tag = False
        self.helper.disable_csrf = True
        # DAILY = 'daily'
        # WEEKLY = 'weekly'
        # CUSTOM_DAY = 'custom_day'
        # FORTNIGHTLY = 'fortnightly'
        # MONTHLY = 'monthly'

        # FREQUENCY = (
        #     ('----------',"----------"),
        #     (DAILY,"Daily"),
        #     (WEEKLY ,"Weekly"),
        #     (CUSTOM_DAY ,"Custom weeksdays"),
        #     (MONTHLY ,"Monthly"),
        #     (FORTNIGHTLY ,"Fortnightly"),
        #     )
        # WEEKS = (
        # ("----------" ,"----------"),
        # ("su" ,"Sunday"),
        # ("mo" ,"Monday"),
        # ("tu" ,"Tuesday"),
        # ("we" ,"Wednesday"),
        # ("th" ,"Thursday"),
        # ("fr" ,"Friday"),
        # ("sa" ,"Saturday")
        # )
        # self.fields['weekdays'] = forms.ChoiceField(choices = WEEKS)
        # self.fields['frequency'] = forms.ChoiceField(choices = FREQUENCY)
        # obj = kwargs.get('instance')
        # if obj:
            # print(obj.frequency)
            # if obj.frequency == "custom_day":
            #     # print("custom_day")
            #     self.fields['week_days'] = forms.MultipleChoiceField(choices = WEEKS)

            # week_str = obj.week_days
            # week_str = week_str[:-1]
            # week_str = week_str[1:]
            # week_str = week_str.replace(" ","")
            # week_str = week_str.replace("'","")
            # initial = [i for i in week_str.split(',')]
            # self.initial['weekdays'] = initial
        self.helper.layout = Layout(
            Div(
                Div(Field('package'), css_class='col-md-6'),
                Div(Field('quantity'), css_class='col-md-6'),
                css_class='row'
                ),
            Div(
                Div(Field('active'), css_class='col-md-6'),
                Div(Field('frequency'), css_class='col-md-6'),
                css_class='row'
                ),
            Div(
                Div(Field('on_date'), css_class='col-md-6'),
                Div(Field('weekdays'), css_class='col-md-6'),
                css_class='row'
                ),
            Div(
                Div(Field('time_st'), css_class='col-md-6'),
                Div(Field('time_end'), css_class='col-md-6'),
                css_class='row'
                ),
            )
    class Meta:
        model = Subscription
        fields = ('package','quantity','active','frequency','on_date','weekdays','time_st','time_end')

class SubscriptionSkipForm(forms.ModelForm):
    def __init__(self,*args,**kwargs):
        super(SubscriptionSkipForm,self).__init__(*args,**kwargs)
        self.fields['package'].widget.attrs['readonly'] = True
        self.fields['quantity'].widget.attrs['readonly'] = True
        self.fields['active'].widget.attrs['readonly'] = True
        self.fields['frequency'].widget.attrs['readonly'] = True
        self.fields['on_date'].widget.attrs['readonly'] = True
        self.fields['weekdays'].widget.attrs['readonly'] = True
        self.fields['time_st'].widget.attrs['readonly'] = True
        self.fields['time_end'].widget.attrs['readonly'] = True

        self.helper = FormHelper()
        self.helper.from_tag = False
        self.helper.disable_csrf = True
        DAILY = 'daily'
        WEEKLY = 'weekly'
        CUSTOM_DAY = 'custom_day'
        FORTNIGHTLY = 'fortnightly'
        MONTHLY = 'monthly'

        FREQUENCY = (
            ('----------',"----------"),
            (DAILY,"Daily"),
            (WEEKLY ,"Weekly"),
            (CUSTOM_DAY ,"Custom weeksdays"),
            (MONTHLY ,"Monthly"),
            (FORTNIGHTLY ,"Fortnightly"),
            )
        WEEKS = (
        ("----------" ,"----------"),
        ("su" ,"Sunday"),
        ("mo" ,"Monday"),
        ("tu" ,"Tuesday"),
        ("we" ,"Wednesday"),
        ("th" ,"Thursday"),
        ("fr" ,"Friday"),
        ("sa" ,"Saturday")
        )
        self.fields['week_days'] = forms.ChoiceField(choices = WEEKS)
        self.fields['frequency'] = forms.ChoiceField(choices = FREQUENCY)
        self.fields['skip_dates'] = forms.CharField(required=False)
        # obj = kwargs.get('instance')
        # if obj:
        #     # print(obj.frequency)
        #     if obj.frequency == "custom_day":
        #         # print("custom_day")
        #         self.fields['week_days'] = forms.MultipleChoiceField(choices = WEEKS)

        #     week_str = obj.week_days
        #     week_str = week_str[:-1]
        #     week_str = week_str[1:]
        #     week_str = week_str.replace(" ","")
        #     week_str = week_str.replace("'","")
        #     initial = [i for i in week_str.split(',')]
        #     self.initial['week_days'] = initial
        self.helper.layout = Layout(
            Div(
                Div(Field('package'), css_class='col-md-6'),
                Div(Field('quantity'), css_class='col-md-6'),
                css_class='row'
                ),
            Div(
                Div(Field('active'), css_class='col-md-6'),
                Div(Field('frequency'), css_class='col-md-6'),
                css_class='row'
                ),
            Div(
                Div(Field('on_date'), css_class='col-md-6'),
                Div(Field('weekdays'), css_class='col-md-6'),
                css_class='row'
                ),
            Div(
                Div(Field('time_st'), css_class='col-md-6'),
                Div(Field('time_end'), css_class='col-md-6'),
                css_class='row'
                ),
            Div(
                Div(Field('skip_up_del'), css_class='col-md-6'),
                Div(Field('skip_dates'), css_class='col-md-6'),
                css_class='row'
                ),
            )
    class Meta:
        model = Subscription
        fields = ('package','quantity','active','frequency','on_date','weekdays','time_st','time_end','skip_up_del','skip_dates')

