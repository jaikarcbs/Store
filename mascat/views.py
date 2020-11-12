from django.shortcuts import render, get_object_or_404, render, redirect
from django.urls import reverse
from django.utils.encoding import force_text
from django.utils.text import slugify
from django.db import transaction
from django.contrib import messages
from django.http import (Http404, HttpResponse, HttpResponseRedirect,
                         JsonResponse)
from dashboard.views import allow_admin_users_only,get_vendor_slug_and_title
from catalog.models import Vendor
from . import models
import django_filters
from django.db import models as django_models
from django.forms import modelformset_factory,formset_factory
from django.forms.models import inlineformset_factory
from . forms import ProductForm,ProductFilterForm
from dashboard.forms import CsvImportForm
from .forms import CategoryForm,TaxclassForm,AttributeoptionForm,BrandForm,HsnCodeForm
from myutils import import_csv as myutils
from mascat import models as mascat_models
import csv
from catalog import models as catalog_models
from . import forms
from django.db.models import ProtectedError

# Create your views here.



def dashboard_catalog_setup(request, template_name='mascat/dashboard_catalog_setup.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    category_qs = models.Category.objects.all()
    if request.method == 'POST' and request.is_ajax():
        form = CsvImportForm(request.POST,request.FILES)
        if form.is_valid():
            csvfile = form.cleaned_data.get("csv_file")
            
            errors, message = myutils.import_categories(csvfile,mascat_models,vendor=None)
            data ={
                'message':None
                }
            if errors:
                data.update({'message':messages.error(request,errors)})
            else:
                data.update({'message':messages.success(request,message)})

            return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )
    return render(request, template_name, locals())


def add_category(request,template_name='mascat/dashboard_catalog_setup_category_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('dashboard_catalog_setup')
    category_qs = models.Category.objects.all()
    # cat_slug_list=[]
    # for cat in category_qs:
    #     cat_slug_list.append(cat.slug)
    if request.method == 'POST':
        form = CategoryForm(request.POST,request.FILES)
        if form.is_valid():
            with transaction.atomic():
                slug = slugify(form.cleaned_data.get('name'))
                obj = form.save(commit=False)
                obj.slug=slug
                obj.save()
                # else:
                #     messages.error(request,"Category Already Exist ")
            return HttpResponseRedirect(success_url)
      
    else:
        form = CategoryForm()
    context = {'category_qs':category_qs,'form':form,'title':"Add Category"}
    return render(request, template_name,context )



def edit_category(request,pk,template_name='mascat/dashboard_catalog_setup_category_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup')
    instance = models.Category.objects.get(pk=pk)
    if request.method == "POST":
        form = CategoryForm(request.POST,request.FILES, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                slug = slugify(form.cleaned_data.get('name'))
                obj = form.save(commit=False)
                obj.slug=slug
                obj.save()
            return HttpResponseRedirect(success_url)
    else:
        form = CategoryForm(instance=instance)
    context = {'form':form,'title':"Update Category"}
    return render(request, template_name,context )



def delete_category(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup')
    try:
        cat = models.Category.objects.get(pk=pk)
        cat.delete()
        messages.error(request,"Successfully Deleted Category ")
    except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
    except Exception as e:
        logger.exception("Unable to delete Record. Unexpected Error occurred.")
        messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
    return HttpResponseRedirect(success_url)


def dashboard_catalog_setup_taxclass(request, template_name='mascat/dashboard_catalog_setup_taxclass.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    tax_qs = models.Taxclass.objects.all()
    return render(request, template_name, locals())


def add_taxclass(request,template_name='mascat/dashboard_catalog_setup_taxclass_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('dashboard_catalog_setup_taxclass')
    tax_qs = models.Taxclass.objects.all()
   
    if request.method == 'POST':
        form = TaxclassForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = TaxclassForm()
    context = {'tax_qs':tax_qs,'form':form,'title':"Add Taxclass"}
    return render(request, template_name,context )



def edit_taxclass(request,pk,template_name='mascat/dashboard_catalog_setup_taxclass_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup_taxclass')
    instance = models.Taxclass.objects.get(pk=pk)
    if request.method == "POST":
        form = TaxclassForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = TaxclassForm(instance=instance)
    context = {'form':form,'title':"Update Taxclass"}
    return render(request, template_name,context )



def delete_taxclass(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup_taxclass')
    try:
        tax = models.Taxclass.objects.get(pk=pk)
        tax.delete()
        messages.error(request,"Successfully Deleted Taxclass ")
    except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
    except Exception as e:
        logger.exception("Unable to delete Record. Unexpected Error occurred.")
        messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
    return HttpResponseRedirect(success_url)




def dashboard_catalog_setup_attributeoption(request, template_name='mascat/dashboard_catalog_setup_attributeoption.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    att_opt = models.AttributeOption.objects.all()
    return render(request, template_name, locals())


def add_attributeoption(request,template_name='mascat/dashboard_catalog_setup_attributeoption_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('dashboard_catalog_setup_attributeoption')
    att_opt = models.AttributeOption.objects.all()
   
    if request.method == 'POST':
        form = AttributeoptionForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = AttributeoptionForm()
    context = {'att_opt':att_opt,'form':form,'title':"Add AttributeOption"}
    return render(request, template_name,context )



def edit_attributeoption(request,pk,template_name='mascat/dashboard_catalog_setup_attributeoption_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup_attributeoption')
    instance = models.AttributeOption.objects.get(pk=pk)
    if request.method == "POST":
        form = AttributeoptionForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = AttributeoptionForm(instance=instance)
    context = {'form':form,'title':"Update AttributeOption"}
    return render(request, template_name,context )



def delete_attributeoption(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup_attributeoption')
    try:
        attrop = models.AttributeOption.objects.get(pk=pk)
        attrop.delete()
        messages.error(request,"Successfully Deleted AttributeOption ")
    except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
    except Exception as e:
        logger.exception("Unable to delete Record. Unexpected Error occurred.")
        messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
    return HttpResponseRedirect(success_url)




def dashboard_catalog_setup_brand(request, template_name='mascat/dashboard_catalog_setup_brand.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    brand_qs = models.Brand.objects.all()
    if request.method == 'POST' and request.is_ajax():
        form = CsvImportForm(request.POST,request.FILES)
        if form.is_valid():
            csvfile = form.cleaned_data.get("csv_file")
            errors, message = myutils.import_brands(csvfile,mascat_models,vendor=None)
            # print(errors,'akkk')
            data ={
                'message':None
                }
            if errors:
                data.update({'message':messages.error(request,errors)})
            else:
                data.update({'message':messages.success(request,message)})

            return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )
    return render(request, template_name, locals())


def add_brand(request,template_name='mascat/dashboard_catalog_setup_brand_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('dashboard_catalog_setup_brand')
    brand_qs = models.Brand.objects.all()
   
    if request.method == 'POST':
        form = BrandForm(request.POST,request.FILES)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                # form.save_m2m()
            return HttpResponseRedirect(success_url)
      
    else:
        form = BrandForm()
    context = {'brand_qs':brand_qs,'form':form,'title':"Add Brand"}
    return render(request, template_name,context )



def edit_brand(request,pk,template_name='mascat/dashboard_catalog_setup_brand_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup_brand')
    instance = models.Brand.objects.get(pk=pk)
    if request.method == "POST":
        form = BrandForm(request.POST,request.FILES, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                # form.save_m2m()
            return HttpResponseRedirect(success_url)
    else:
        form = BrandForm(instance=instance)
    context = {'form':form,'title':"Update Brand"}
    return render(request, template_name,context )



def delete_brand(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup_brand')
    try:
        brand = models.Brand.objects.get(pk=pk)
        brand.delete()
        messages.error(request,"Successfully Deleted Brand ")
    except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
    except Exception as e:
        logger.exception("Unable to delete Record. Unexpected Error occurred.")
        messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
    return HttpResponseRedirect(success_url)



def dashboard_catalog_setup_hsncode(request, template_name='mascat/dashboard_catalog_setup_hsncode.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    hsncode_qs = models.HsnCode.objects.all()
    if request.method == 'POST' and request.is_ajax() :
        form = CsvImportForm(request.POST,request.FILES)
        if form.is_valid():
            csvfile = form.cleaned_data.get("csv_file")
            # app = mascat_models
            errors, message = myutils.import_hsn_codes(csvfile,mascat_models)
            data ={
                'message':None
                }
            if errors:
                data.update({'message':messages.error(request,errors)})
            else:
                data.update({'message':messages.success(request,message)})

            return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )
    return render(request, template_name, locals())


def add_hsncode(request,template_name='mascat/dashboard_catalog_setup_hsncode_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('dashboard_catalog_setup_hsncode')
    hsncode_qs = models.HsnCode.objects.all()
   
    if request.method == 'POST':
        form = HsnCodeForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = HsnCodeForm()
    context = {'hsncode_qs':hsncode_qs,'form':form,'title':"Add Hsncode"}
    return render(request, template_name,context )



def edit_hsncode(request,pk,template_name='mascat/dashboard_catalog_setup_hsncode_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup_hsncode')
    instance = models.HsnCode.objects.get(pk=pk)
    if request.method == "POST":
        form = HsnCodeForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = HsnCodeForm(instance=instance)
    context = {'form':form,'title':"Update Hsncode"}
    return render(request, template_name,context )



def delete_hsncode(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup_hsncode')
    try:
        hsncode = models.HsnCode.objects.get(pk=pk)
        hsncode.delete()
        messages.error(request,"Successfully Deleted Hsncode ")
    except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
    except Exception as e:
        logger.exception("Unable to delete Record. Unexpected Error occurred.")
        messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
    return HttpResponseRedirect(success_url)


class ProductFilter(django_filters.FilterSet):

    class Meta:
        model = models.Product
        fields = ('title',)
        form = ProductFilterForm
        filter_overrides = {
            django_models.CharField: {
                'filter_class': django_filters.CharFilter,
                'extra': lambda f: {
                    'lookup_expr': 'icontains',
                },
            },
            django_models.BooleanField: {
                'filter_class': django_filters.BooleanFilter,
                'extra': lambda f: {
                    'widget': forms.CheckboxInput,
                },
            },
        }

def dashboard_catalog_setup_product(request, template_name='mascat/dashboard_catalog_setup_product.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    product_qs = models.Product.objects.all()
    filter_qs = ProductFilter(request.GET, queryset=product_qs)
    if request.method == 'POST' and request.is_ajax():
        form = CsvImportForm(request.POST,request.FILES)
        if form.is_valid():
            csvfile = form.cleaned_data.get("csv_file")
            # app = mascat_models
            errors, message = myutils.import_products(csvfile,mascat_models)
            data ={
                'message':None
                }
            if errors:
                data.update({'message':messages.error(request,errors)})
            else:
                data.update({'message':messages.success(request,message)})

            return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )
    # context ={'filter':filter_qs}
    return render(request, template_name, locals())

 

ProductAttributeFormset= modelformset_factory(models.ProductAttribute,form=forms.ProductAttributeForm,can_delete=True, extra=1)
ProductVariationAttributeFormset= modelformset_factory(models.ProductVariationAttribute,form=forms.ProductVariationAttributeForm,can_delete=True, extra=1)
ProductCategoriesFormset = modelformset_factory(models.ProductCategories,form=forms.ProductCategoriesForm, can_delete=True, extra=1)
IntraStateTaxFormset = modelformset_factory(models.IntraStateTax,form=forms.IntraStateTaxForm,can_delete=True,  extra=1)
InterStateTaxFormset = modelformset_factory(models.InterStateTax,form=forms.InterStateTaxForm,can_delete=True,  extra=1)


def add_product(request,template_name='mascat/dashboard_catalog_setup_product_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('dashboard_catalog_setup_product')
    product_qs = models.Product.objects.all()
   
    if request.method == 'POST':
        form = ProductForm(request.POST)
        attr_formset =ProductAttributeFormset(request.POST,request.FILES,prefix='attr')
        variation_att_formset =ProductVariationAttributeFormset(request.POST,prefix='varattr')
        categories_formset =ProductCategoriesFormset(request.POST,prefix='cat')
        intra_formset =IntraStateTaxFormset(request.POST,prefix='intra')
        inter_formset =InterStateTaxFormset(request.POST,prefix='inter')
        
        if form.is_valid() and attr_formset.is_valid() and variation_att_formset.is_valid() and categories_formset.is_valid() and intra_formset.is_valid() and inter_formset.is_valid():
            with transaction.atomic():
                product = form.save()
                for attr_form in attr_formset:
                    attr = attr_form.cleaned_data
                    if attr:
                        attribute = attr_form.save(commit=False)
                        attribute.product = product
                        attribute.save()

                for var_form in variation_att_formset:
                    var = var_form.cleaned_data
                    if var:
                        var_attribute = var_form.save(commit=False)
                        var_attribute.product = product
                        var_attribute.save()

                for cat_form in categories_formset:
                    cat = cat_form.cleaned_data
                    if cat:
                        categories = cat_form.save(commit=False)
                        categories.product = product
                        categories.save()

                for intra_form in intra_formset:
                    intra = intra_form.cleaned_data
                    if intra:
                        intra = intra_form.save(commit=False)
                        intra.product = product
                        intra.save()

                for inter_form in inter_formset:
                    inter = inter_form.cleaned_data
                    if inter:
                        inter = inter_form.save(commit=False)
                        inter.product = product
                        inter.save()

            return HttpResponseRedirect(success_url)
      
    else:
        form = ProductForm()
        attr_formset =ProductAttributeFormset(prefix='attr',queryset=models.ProductAttribute.objects.none())
        variation_att_formset =ProductVariationAttributeFormset(prefix='varattr',queryset=models.ProductVariationAttribute.objects.none())
        categories_formset =ProductCategoriesFormset(prefix='cat',queryset=models.ProductCategories.objects.none())
        intra_formset =IntraStateTaxFormset(prefix='intra',queryset=models.IntraStateTax.objects.none())
        inter_formset =InterStateTaxFormset(prefix='inter',queryset=models.InterStateTax.objects.none())
        
    context = {'product_qs':product_qs,'form':form,'attr_formset':attr_formset,'intra_formset':intra_formset,'inter_formset':inter_formset,'variation_att_formset':variation_att_formset,'categories_formset':categories_formset,'title':"Add Product"}
    return render(request, template_name,context )




def edit_product(request,pk,template_name='mascat/dashboard_catalog_setup_product_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('dashboard_catalog_setup_product')
    instance = models.Product.objects.get(pk=pk)
    att_insance = models.ProductAttribute.objects.filter(product=instance)
    var_instance= models.ProductVariationAttribute.objects.filter(product=instance)
    cat_instance=models.ProductCategories.objects.filter(product=instance)
    intra_instance=models.IntraStateTax.objects.filter(product=instance)
    inter_instance=models.InterStateTax.objects.filter(product=instance)

    if request.method == 'POST':
        form = ProductForm(request.POST,request.FILES,instance=instance)
        attr_formset =ProductAttributeFormset(request.POST,prefix='attr')
        variation_att_formset =ProductVariationAttributeFormset(request.POST,prefix='varattr')
        categories_formset =ProductCategoriesFormset(request.POST,prefix='cat')
        intra_formset =IntraStateTaxFormset(request.POST,prefix='intra')
        inter_formset =InterStateTaxFormset(request.POST,prefix='inter')

        if form.is_valid() and attr_formset.is_valid() and variation_att_formset.is_valid() and categories_formset.is_valid() and intra_formset.is_valid() and inter_formset.is_valid():
            with transaction.atomic():
                product = form.save()

                for attr_form in attr_formset:
                    attr = attr_form.cleaned_data
                    if attr.get('id'):
                        if not attr.get('DELETE'):
                            attr_up_dict= attr.copy()
                            attr_up_dict['id']=attr.get('id').id
                            attr_up_dict.pop('DELETE')
                            models.ProductAttribute.objects.filter(id=attr.get('id').id).update(**attr_up_dict)
                        else:
                            models.ProductAttribute.objects.filter(id=attr.get('id').id).delete()
                    else:
                        if attr.get('attribute'):
                            attribute = attr_form.save(commit=False)
                            attribute.product = product
                            attribute.save()

                for var_form in variation_att_formset:
                    var = var_form.cleaned_data
                    if var.get('id'):
                        if not var.get('DELETE'):
                            var_up_dict= var.copy()
                            var_up_dict['id']=var.get('id').id
                            var_up_dict.pop('DELETE')
                            models.ProductVariationAttribute.objects.filter(id=var.get('id').id).update(**var_up_dict)
                        else:
                            models.ProductVariationAttribute.objects.filter(id=var.get('id').id).delete()
                    
                    else:
                        if var.get('attribute'):
                            var_attribute = var_form.save(commit=False)
                            var_attribute.product = product
                            var_attribute.save()

                for cat_form in categories_formset:
                    cat = cat_form.cleaned_data
                    if cat.get('id'):
                        if not cat.get('DELETE'):
                            cat_up_dict= cat.copy()
                            cat_up_dict['id']=cat.get('id').id
                            cat_up_dict.pop('DELETE')
                            models.ProductCategories.objects.filter(id=cat.get('id').id).update(**cat_up_dict)
                        else:
                            models.ProductCategories.objects.filter(id=cat.get('id').id).delete()
                    
                    else:
                        if cat.get('category'):
                            categories = cat_form.save(commit=False)
                            categories.product = product
                            categories.save()

                for intra_form in intra_formset:
                    intra = intra_form.cleaned_data
                    if intra.get('id'):
                        if not intra.get('DELETE'):
                            intra_up_dict= intra.copy()
                            intra_up_dict['id']=intra.get('id').id
                            intra_up_dict.pop('DELETE')
                            models.IntraStateTax.objects.filter(id=intra.get('id').id).update(**intra_up_dict)
                        else:
                            models.IntraStateTax.objects.filter(id=intra.get('id').id).delete()
                    
                    else:
                        if intra.get('tax_class'):
                            intra = intra_form.save(commit=False)
                            intra.product = product
                            intra.save()

                for inter_form in inter_formset:
                    inter = inter_form.cleaned_data
                    if inter.get('id'):
                        if not inter.get('DELETE'):
                            inter_up_dict= inter.copy()
                            inter_up_dict['id']=inter.get('id').id
                            inter_up_dict.pop('DELETE')
                            models.InterStateTax.objects.filter(id=inter.get('id').id).update(**inter_up_dict)
                        else:
                            models.InterStateTax.objects.filter(id=inter.get('id').id).delete()
                    
                    else:
                        if inter.get('tax_class'):
                            inter = inter_form.save(commit=False)
                            inter.product = product
                            inter.save()

            return HttpResponseRedirect(success_url)
        
    else:
        form = ProductForm(instance=instance)
        attr_formset =ProductAttributeFormset(prefix='attr',queryset=att_insance)
        variation_att_formset =ProductVariationAttributeFormset(prefix='varattr',queryset=var_instance)
        categories_formset =ProductCategoriesFormset(prefix='cat',queryset=cat_instance)
        intra_formset =IntraStateTaxFormset(prefix='intra',queryset=intra_instance)
        inter_formset =InterStateTaxFormset(prefix='inter',queryset=inter_instance)
    
    context = {'instance':instance,'form':form,'attr_formset':attr_formset,'intra_formset':intra_formset,'inter_formset':inter_formset,'variation_att_formset':variation_att_formset,'categories_formset':categories_formset,'title':"Update Product"}
    return render(request, template_name,context )



def delete_product(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup_product')
    try:
        product = models.Product.objects.get(pk=pk)
        product.delete()
        messages.error(request,"Successfully Deleted Product ")
    except ProtectedError as e2:
            messages.error(request, "Unable to delete Record Since it is being referenced elsewhere. Please delete referenced records and then try deleting again !")
    except Exception as e:
        logger.exception("Unable to delete Record. Unexpected Error occurred.")
        messages.error(request, "Unable to delete Record. Unexpected Error occurred.")
    
    return HttpResponseRedirect(success_url)



def super_admin_dashboard_category_download_csvfile(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="category.csv"'  
    cat_qs = models.Category.objects.all() 
    writer = csv.writer(response)  
    writer.writerow(['header_row','category1','category2','category3'])  
   
    return response  


def super_admin_dashboard_hsncode_download_csvfile(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="hsncode.csv"'  
    hsn_qs = models.HsnCode.objects.all() 
    writer = csv.writer(response)  
    writer.writerow(['header_row','chapter','title','description'])  
    for hsn in hsn_qs:
            writer.writerow(['',hsn.chapter,hsn.title,hsn.description]) 
   
    return response  

def super_admin_dashboard_brand_download_csvfile(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="brand.csv"'  
    cat_qs = models.Brand.objects.all() 
    writer = csv.writer(response)  
    writer.writerow(['header_row','title','description','image','is_top_brand','category'])  
    return response  

def super_admin_dashboard_product_download_csvfile(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="product.csv"'  
    product_qs = models.Product.objects.all() 
    writer = csv.writer(response)  
    writer.writerow([
        'header_row',
        'sku',
        'category',
        'title',
        'bar_code',
        'description',
        'detail_description',
        'image_url',
        'image_url2',
        'image_url3',
        'image_url4',
        'manufacturer',
        'brand_info',
        'tax_class',
        'weight_in_grams',
        'cod_not_applicable',
        'is_a_product_variant',
        'is_base_product',
        'base_product',
        'intra_state_taxes',
        'hsn_code',  
        'prod_id',
        'brand_abrv'])
    # for prod in product_qs:
    #     writer.writerow([
    #     '',
    #     prod.categories,
    #     prod.title,  
    #     prod.description,  
    #     '',  
    #     '',
    #     '',
    #     '',
    #     '',
    #     prod.manufacturer,
    #     prod.brand_info,
    #     prod.tax_class,
    #     prod.weight_in_grams,
    #     prod.cod_not_applicable,
    #     prod.is_a_product_variant,
    #     prod.is_base_product,
    #     prod.base_product
    #     ])  
    return response  