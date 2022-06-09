from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, ButtonHolder, Submit, Div, Field
import decimal
from support.models import Query, Conversation
import re
from django.utils.encoding import force_text
from django.utils.text import slugify
from django.conf import settings
from .models import CustCredLimit
from django.contrib.auth.models import User


class CustCredLimitForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.vendor_slug = kwargs.pop('vendor_slug')
        super(CustCredLimitForm, self).__init__(*args, **kwargs)
        self.fields['customer'].required = True
        self.fields['customer'].queryset = User.objects.all() 

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div(Field('is_temp'), css_class="col-md-4"),
                Div(Field('valid_from'), css_class="col-md-4"),
                Div(Field('valid_to'), css_class="col-md-4"),
                css_class='row'
            ),
            Div(
                Div(Field('customer'), css_class="col-md-6"),
                Div(Field('cred_limit'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('status'), css_class="col-md-6"),
                Div(Field('given_by_user'), css_class="col-md-6"),
                css_class='row'
            ), 
           
        )

        for f in self.fields:
            if type(self.fields[f]) is forms.DateTimeField:
                print("came here")
                self.fields[f].widget = forms.DateTimeInput(format='%Y-%m-%d  %H:%M')
                self.fields[f].widget.attrs['class'] = 'datetimepicker'

    class Meta:
        model = CustCredLimit
        fields =(
        'status',
        'customer',
        'cred_limit',
        'given_by_user',
        'is_temp',
        'valid_from',
        'valid_to',
        )

    def clean(self):
        vendor_slug =self.vendor_slug
        customer =self.cleaned_data.get('customer')
        msg = 'CustCredLimit form customer {0} Already Exist'.format(customer)
        if self.instance.pk:
            try:
                prod = CustCredLimit.objects.exclude(id=self.instance.pk).get(vendor__slug=vendor_slug,customer=customer)
                raise forms.ValidationError(msg)
            except CustCredLimit.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
            except CustCredLimit.DoesNotExist:
                pass

        else:

            try:
                prod = CustCredLimit.objects.get(vendor__slug=vendor_slug,customer=customer)
                raise forms.ValidationError(msg)
            except CustCredLimit.MultipleObjectsReturned:
                raise forms.ValidationError(msg)
            except CustCredLimit.DoesNotExist:
                pass
            
                
        return self.cleaned_data
