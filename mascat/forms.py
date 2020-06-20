from django import forms
from django.utils.encoding import force_text
from django.utils.text import slugify
from crispy_forms.helper import FormHelper
from django.forms.models import inlineformset_factory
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
        'is_active',
        'meta_keywords',
        'meta_description',
        'commission_percent',
        'show_in_main_menu',
        'menu_order',
        'show_in_faceted_nav',
        'parent',
        'image',)


    # def clean(self):
    #     name =self.cleaned_data.get('name')
    #     vendor =self.cleaned_data.get('vendor')
    #     slug = slugify(name)
        
    #         # raise forms.ValidationError(' purchase_price fields is required')
    #     if vendor:
    #         ven_category_qs = models.Category.objects.filter(vendor=vendor)
    #         cat_ven_slug_list=[]
    #         for cat in ven_category_qs:
    #             cat_ven_slug_list.append(cat.slug)
    #         if slug in cat_ven_slug_list:
    #             raise forms.ValidationError('Category Already Exist')
        
    #     return self.cleaned_data

class CategoryEditForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(CategoryEditForm, self).__init__(*args, **kwargs)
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
                Div('show_in_right_nav', css_class="col-md-3"),
                Div('show_in_filter', css_class="col-md-3"),
                css_class='row'
            ),
        )

    class Meta:
        model = models.AttributeOption
        fields =('title',
        'description',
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


class ProductFilterForm(forms.Form):

    def __init__(self, *args, **kwargs):
        super(ProductFilterForm, self).__init__(*args, **kwargs)

        self.fields['title'].label = 'Product Name'
        

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = False
        self.helper.layout = Layout(
            Div(
                Div('title', css_class="col-md-4"),
                css_class="row")
        )


class ProductForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(ProductForm, self).__init__(*args, **kwargs)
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
                Div('brand_info', css_class="col-md-4"),
                css_class='row'
            ),
        )

    class Meta:
        model = models.Product
        fields =('title',
        'description',
    'manufacturer',
    'brand_info',
    'sku',
    'is_active',
    'is_bestseller',
    'is_featured',
    'quantity',
    'detail_description',
    'meta_keywords',
    'meta_description',
    'image',
    'image2',
    'image3',
    'image4',
    'image_thumbnail',
    'image_thumbnail2',
    'image_thumbnail3',
    'image_thumbnail4',
    'image_caption',
    'weight_in_grams',
    'tax_class',
    # 'intra_state_taxes',
    # 'inter_state_taxes',
    'technical_sheet_filepath',
    'brochure_url',
    'directions_for_use_url',
    'stock_alert_threshold_qty',
    'is_base_product',
    'cod_not_applicable',
    'is_a_product_variant',
    'base_product',
    'hsn_code',
    'reward_points',
    )

    def clean(self):
        is_base_product = self.cleaned_data.get("is_base_product")
        is_a_product_variant = self.cleaned_data.get("is_a_product_variant")
        base_product = self.cleaned_data.get("base_product")

        # import pdb; pdb.set_trace()
        if is_base_product == True and is_a_product_variant==True:
            raise forms.ValidationError(
                "A Product cannot be a base product and a variant product at the same time !" )

        if is_a_product_variant == True and not base_product:
            raise forms.ValidationError(
                "Please select a base product !" )

        if is_base_product == True and base_product:
            raise forms.ValidationError(
                "Please de select base product. A base product cannot have a base product !" )
        return self.cleaned_data

# ProductAttribute
# ProductVariationAttribute

 
ProductAttributeFormset= inlineformset_factory(models.Product,models.ProductAttribute,fields='__all__', extra=1)
ProductVariationAttributeFormset= inlineformset_factory(models.Product,models.ProductVariationAttribute,fields='__all__', extra=1)
ProductCategoriesFormset = inlineformset_factory(models.Product, models.ProductCategories, fields='__all__', extra=1)
