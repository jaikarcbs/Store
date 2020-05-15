import re

from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, ButtonHolder, Submit, Field
from django import forms

from dental_labs.models import RatingReview, Order, MaterialBrand


def strip_non_numbers(data):
    """ gets rid of all non-number characters """
    non_numbers = re.compile('\D')
    return non_numbers.sub('', data)


class ServiceReviewForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(ServiceReviewForm, self).__init__(
            *args, **kwargs)  # Call to ModelForm constructor
        # self.fields['rating'].widget.attrs['style'] = 'width:100px'

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset('Write a review',
                     'lab_service',
                     'lab',
                     'user',
                     'title',
                     'rating',
                     'content',
                     'is_approved',
                     ),

            # ButtonHolder(
            #     Button('submit_review', 'Submit', ), Button('cancel_review','Cancel')
            # )
        )

    class Meta:
        model = RatingReview
        exclude = ('user', 'lab', 'lab_service', 'is_approved')


class CheckoutForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(CheckoutForm, self).__init__(*args, **kwargs)
        self.fields['shipping_zip'].widget.attrs['size'] = '6'
        self.fields['billing_zip'].widget.attrs['size'] = '6'

        self.fields['shipping_country'].required = False
        self.fields['billing_country'].required = False

    class Meta:
        model = Order
        # exclude = ('status', 'ip_address', 'user', 'transaction_id',)

        fields = (
            u'id',
            # 'created',
            # 'modified',
            'email',
            'phone',
            'shipping_name',
            'shipping_address_1',
            'shipping_address_2',
            'shipping_city',
            'shipping_city_name',
            'shipping_state_name',
            'shipping_state',
            'shipping_country',
            'shipping_zip',
            'billing_name',
            'billing_address_1',
            'billing_address_2',
            'billing_city',
            'billing_city_name',
            'billing_state_name',
            'billing_state',
            'billing_country',
            'billing_zip',
            # 'order_date',
            # 'status',
            # 'ip_address',
            # 'user',
            # 'transaction_id',
            'patient_name',
            'patient_age',
            'patient_gender',
            'due_date',
            'shade',
            'material',
            'pontic_design',
            'teeth',
            'cervical',
            'middle',
            'incisal_occlusal',
            'upper_left',
            'upper_right',
            'lower_left',
            'lower_right',
            'fpd_upper_lower',
            'lab',
            'lab_title',
            'lab_state_id',
        )

    # patient_gender = forms.ChoiceField(
    #     widget=forms.RadioSelect, choices=Order.GENDER_CHOICES, required=False)
    # shade = forms.ChoiceField(
    #     widget=forms.RadioSelect, choices=Order.SHADES, required=False)
    # pontic_design = forms.ChoiceField(
    #     widget=forms.RadioSelect, choices=Order.PONTIC_DESIGNS, required=False)
    # teeth = forms.ChoiceField(
    #     widget=forms.RadioSelect, choices=Order.TEETH_CHOICE, required=False)
    # fpd_upper_lower = forms.ChoiceField(
    #     widget=forms.RadioSelect, choices=Order.FPD_CHOICES, required=False)

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        stripped_phone = strip_non_numbers(phone)
        if len(stripped_phone) < 10:
            raise forms.ValidationError('Enter a valid phone number with area code.(e.g 555-555-5555)')
        return self.cleaned_data['phone']


# checkout wizard
class CheckoutAddressForm(forms.ModelForm):
    billing_address_same_as_shipping_address = forms.BooleanField(required=False)

    def __init__(self, *args, **kwargs):
        super(CheckoutAddressForm, self).__init__(*args, **kwargs)

        self.fields['shipping_city_name'].required = True

        self.fields['billing_name'].required = False
        self.fields['billing_address_1'].required = False
        # self.fields['billing_address_2'].required=False
        self.fields['billing_city_name'].required = False
        self.fields['billing_state'].required = False
        self.fields['billing_country'].required = False
        self.fields['billing_zip'].required = False

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset(
                'Contact Info',

                'email',
                'phone', ),
            Fieldset(
                'Shipping Address',

                'shipping_name',
                'shipping_address_1',
                'shipping_address_2',
                'shipping_city_name',
                'shipping_state',
                'shipping_country',
                'shipping_zip', ),
            Field('billing_address_same_as_shipping_address'),
            Fieldset(
                'Billing Address',

                'billing_name',
                'billing_address_1',
                'billing_address_2',
                'billing_city_name',
                'billing_state',
                'billing_country',
                'billing_zip',

                css_id="blg_address_fldset"
            ),

            ButtonHolder(
                Submit('submit', 'Continue', )
            )
        )

    class Meta:
        model = Order
        fields = (
            'email',
            'phone',

            'shipping_name',
            'shipping_address_1',
            'shipping_address_2',
            'shipping_city_name',
            'shipping_state',
            'shipping_country',
            'shipping_zip',

            'billing_address_same_as_shipping_address',

            'billing_name',
            'billing_address_1',
            'billing_address_2',
            'billing_city_name',
            'billing_state',
            'billing_country',
            'billing_zip',
        )

    def clean(self):
        cleaned_data = super(CheckoutAddressForm, self).clean()

        billing_address_same_as_shipping_address = cleaned_data.get(
            'billing_address_same_as_shipping_address')

        shipping_name = cleaned_data.get('shipping_name')
        shipping_address_1 = cleaned_data.get('shipping_address_1')
        shipping_address_2 = cleaned_data.get('shipping_address_2')
        shipping_city_name = cleaned_data.get('shipping_city_name')
        shipping_state = cleaned_data.get('shipping_state')
        shipping_country = cleaned_data.get('shipping_country')
        shipping_zip = cleaned_data.get('shipping_zip')

        billing_name = cleaned_data.get('billing_name')
        billing_address_1 = cleaned_data.get('billing_address_1')
        billing_address_2 = cleaned_data.get('billing_address_2')
        billing_city_name = cleaned_data.get('billing_city_name')
        billing_state = cleaned_data.get('billing_state')
        billing_country = cleaned_data.get('billing_country')
        billing_zip = cleaned_data.get('billing_zip')

        if not billing_address_same_as_shipping_address:

            if not billing_name:
                self.add_error('billing_name', 'This field is required.')
            if not billing_address_1:
                self.add_error('billing_address_1', 'This field is required.')
            if not billing_city_name:
                self.add_error('billing_city_name', 'This field is required.')
            if not billing_state:
                self.add_error('billing_state', 'This field is required.')
            if not billing_country:
                self.add_error('billing_country', 'This field is required.')
            if not billing_zip:
                self.add_error('billing_zip', 'This field is required.')
        else:
            billing_name = shipping_name
            billing_address_1 = shipping_address_1
            billing_address_2 = shipping_address_2
            billing_city_name = shipping_city_name
            billing_state = shipping_state
            billing_country = shipping_country
            billing_zip = shipping_zip

            cleaned_data['billing_name'] = shipping_name
            cleaned_data['billing_address_1'] = shipping_address_1
            cleaned_data['billing_address_2'] = shipping_address_2
            cleaned_data['billing_city_name'] = shipping_city_name
            cleaned_data['billing_state'] = shipping_state
            cleaned_data['billing_country'] = shipping_country
            cleaned_data['billing_zip'] = shipping_zip

            if not billing_name:
                self.add_error('billing_name', 'This field is required.')
            if not billing_address_1:
                self.add_error('billing_address_1', 'This field is required.')
            if not billing_city_name:
                self.add_error('billing_city_name', 'This field is required.')
            if not billing_state:
                self.add_error('billing_state', 'This field is required.')
            if not billing_country:
                self.add_error('billing_country', 'This field is required.')
            if not billing_zip:
                self.add_error('billing_zip', 'This field is required.')
        return cleaned_data

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        stripped_phone = strip_non_numbers(phone)
        if len(stripped_phone) < 10:
            raise forms.ValidationError(
                'Enter a valid phone number with area code.(e.g 555-555-5555)')
        return self.cleaned_data['phone']


class CheckoutConfirmationForm(forms.Form):

    def __init__(self, *args, **kwargs):
        super(CheckoutConfirmationForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(

            ButtonHolder(
                Submit('submit', 'Place Order', )
            )
        )
    # shipping_charges = forms.DecimalField(max_digits=9, decimal_places=2)
    # shipping_charges_slab_from_gms = forms.DecimalField(
    #     max_digits=9, decimal_places=2)
    # shipping_charges_slab_to_gms = forms.DecimalField(
    #     max_digits=9, decimal_places=2)

    # total_amount = forms.DecimalField(max_digits=9, decimal_places=2)
    # cash_on_delivery_percent = forms.DecimalField(
    #     max_digits=9, decimal_places=2)
    # cash_on_delivery_charges = forms.DecimalField(
    #     max_digits=9, decimal_places=2)
    # payment_method = forms.CharField()

    # def __init__(self, *args, **kwargs):
    #     print "confirm"
    # print kwargs.pop('shipping_charges', decimal.Decimal('0.0'))
    #     initial = kwargs.get('initial', {})
    #     initial['shipping_charges'] = kwargs.pop(
    #         'shipping_charges', decimal.Decimal('0.0'))
    #     initial['shipping_charges_slab_from_gms'] = kwargs.pop(
    #         'shipping_charges_slab_from_gms', decimal.Decimal('0.0'))
    #     initial['shipping_charges_slab_to_gms'] = kwargs.pop(
    #         'shipping_charges_slab_to_gms', decimal.Decimal('0.0'))

    #     initial['payment_method'] = kwargs.pop('payment_method', "")
    #     initial['cash_on_delivery_percent'] = kwargs.pop(
    #         'cash_on_delivery_percent', decimal.Decimal('0.0'))
    #     initial['cash_on_delivery_charges'] = kwargs.pop(
    #         'cash_on_delivery_charges', decimal.Decimal('0.0'))

    #     initial['total_amount'] = kwargs.pop(
    #         'total_amount', decimal.Decimal('0.0'))

    # self.fields['shipping_charges'].initial = kwargs.pop('shipping_charges', decimal.Decimal('0.0'))

    #     kwargs['initial'] = initial
    #     super(CheckoutConfirmationForm, self).__init__(*args, **kwargs)
