from django import forms

from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, ButtonHolder, Submit,Button, Div
from . import models



class CategoryForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(CategoryForm, self).__init__(*args, **kwargs)
        self.fields['name'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div('name', css_class="col-md-6"),
                Div('description', css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div('meta_keywords', css_class="col-md-3"),
                Div('meta_description', css_class="col-md-3"),
                Div('commission_percent', css_class="col-md-2"),
                Div('show_in_main_menu', css_class="col-md-2"),
                Div('is_active', css_class="col-md-2"),

                css_class='row'
            ),
             Div(
                Div('vendor', css_class="col-md-3"),
                Div('menu_order', css_class="col-md-2"),
                Div('show_in_faceted_nav', css_class="col-md-2"),
                Div('parent', css_class="col-md-3"),
                Div('image', css_class="col-md-2"),

                css_class='row'
            ),
        )



    class Meta:
        model = models.Category
        fields =('name',
        'description',
        'vendor',
        'is_active',
        'meta_keywords',
        'meta_description',
        'commission_percent',
        'show_in_main_menu',
        'menu_order',
        'show_in_faceted_nav',
        'parent',
        'image',)




class TaxclassForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(TaxclassForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div('title', css_class="col-md-6"),
                Div('description', css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div('tax_percent', css_class="col-md-3"),
                css_class='row'
            ),
        )

    class Meta:
        model = models.Taxclass
        fields =('title',
        'description',
        'tax_percent',
        )




class AttributeoptionForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(AttributeoptionForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div('title', css_class="col-md-6"),
                Div('description', css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div('vendor', css_class="col-md-3"),
                Div('show_in_right_nav', css_class="col-md-3"),
                Div('show_in_filter', css_class="col-md-3"),
                css_class='row'
            ),
        )

    class Meta:
        model = models.AttributeOption
        fields =('title',
        'description',
        'vendor',
        'show_in_right_nav',
        'show_in_filter',
        )





class BrandForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(BrandForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div('title', css_class="col-md-6"),
                Div('description', css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div('categories', css_class="col-md-3"),
                Div('vendor', css_class="col-md-3"),
                Div('image', css_class="col-md-3"),
                Div('is_top_brand', css_class="col-md-3"),
                css_class='row'
            ),
        )

    class Meta:
        model = models.Brand
        fields =('title',
        'description',
        'categories',
        'vendor',
        'image',
        'is_top_brand',
        )

class HsnCodeForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(HsnCodeForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div('title', css_class="col-md-6"),
                Div('description', css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div('chapter', css_class="col-md-3"),
                css_class='row'
            ),
        )

    class Meta:
        model = models.HsnCode
        fields =('title',
        'description',
        'chapter',
       
        )


class ProductForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(ProductForm, self).__init__(*args, **kwargs)
        self.fields['product'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div('product', css_class="col-md-6"),
                Div('attribute', css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div('value', css_class="col-md-3"),
                css_class='row'
            ),
        )

    class Meta:
        model = models.ProductAttribute
        fields =('product',
        'attribute',
        'value',
       
        )

from django.forms.models import inlineformset_factory

productFormset = inlineformset_factory(models.Product, models.ProductAttribute,ProductForm, extra=1)
