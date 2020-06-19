from django.shortcuts import render, get_object_or_404, render, redirect
from django.urls import reverse
from django.utils.encoding import force_text
from django.utils.text import slugify
from django.db import transaction
from django.contrib import messages
from django.http import HttpResponse, HttpResponseRedirect
from dashboard.views import allow_admin_users_only,get_vendor_slug_and_title
from catalog.models import Vendor
from . import models
from .forms import CategoryForm,CategoryEditForm,TaxclassForm,AttributeoptionForm,BrandForm,HsnCodeForm
# Create your views here.



def dashboard_catalog_setup(request, template_name='mascat/dashboard_catalog_setup.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    category_qs = models.Category.objects.all()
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
        form = CategoryForm(request.POST)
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
        form = CategoryEditForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                slug = slugify(form.cleaned_data.get('name'))
                obj = form.save(commit=False)
                obj.slug=slug
                obj.save()
            return HttpResponseRedirect(success_url)
    else:
        form = CategoryEditForm(instance=instance)
    context = {'form':form,'title':"Update Category"}
    return render(request, template_name,context )



def delete_category(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup')
    cat = models.Category.objects.get(pk=pk)
    cat.delete()
    messages.error(request,"Successfully Deleted Category ")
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
    tax = models.Taxclass.objects.get(pk=pk)
    tax.delete()
    messages.error(request,"Successfully Deleted Taxclass ")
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
    attrop = models.AttributeOption.objects.get(pk=pk)
    attrop.delete()
    messages.error(request,"Successfully Deleted AttributeOption ")
    return HttpResponseRedirect(success_url)




def dashboard_catalog_setup_brand(request, template_name='mascat/dashboard_catalog_setup_brand.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    brand_qs = models.Brand.objects.all()
    return render(request, template_name, locals())


def add_brand(request,template_name='mascat/dashboard_catalog_setup_brand_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('dashboard_catalog_setup_brand')
    brand_qs = models.Brand.objects.all()
   
    if request.method == 'POST':
        form = BrandForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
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
        form = BrandForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = BrandForm(instance=instance)
    context = {'form':form,'title':"Update Brand"}
    return render(request, template_name,context )



def delete_brand(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('dashboard_catalog_setup_brand')
    brand = models.Brand.objects.get(pk=pk)
    brand.delete()
    messages.error(request,"Successfully Deleted Brand ")
    return HttpResponseRedirect(success_url)



def dashboard_catalog_setup_hsncode(request, template_name='mascat/dashboard_catalog_setup_hsncode.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    hsncode_qs = models.HsnCode.objects.all()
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
    hsncode = models.HsnCode.objects.get(pk=pk)
    hsncode.delete()
    messages.error(request,"Successfully Deleted Hsncode ")
    return HttpResponseRedirect(success_url)






def dashboard_catalog_setup_product(request, template_name='mascat/dashboard_catalog_setup_product.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    product_qs = models.Product.objects.all()
    return render(request, template_name, locals())

from . forms import ProductForm
# IntraStateTax
# InterStateTax
# ProductCategories
# ProductAttribute
# ProductVariationAttribute
from django.forms.models import inlineformset_factory

 
ProductAttributeFormset= inlineformset_factory(models.Product,models.ProductAttribute,fields='__all__', extra=1)
ProductVariationAttributeFormset= inlineformset_factory(models.Product,models.ProductVariationAttribute,fields='__all__', extra=1)
ProductCategoriesFormset = inlineformset_factory(models.Product, models.ProductCategories, fields='__all__', extra=1)


def add_product(request,template_name='mascat/dashboard_catalog_setup_product_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('dashboard_catalog_setup_hsncode')
    product_qs = models.Product.objects.all()
   
    if request.method == 'POST':
        form = ProductForm(request.POST)
        attr_formset =ProductAttributeFormset(request.POST,prefix='attr')
        variation_att_formset =ProductVariationAttributeFormset(request.POST,prefix='varattr')
        categories_formset =ProductCategoriesFormset(request.POST,prefix='cat')
        if form.is_valid() and attr_formset.is_valid() and variation_att_formset.is_valid() and categories_formset.is_valid():
            with transaction.atomic():
                form.save()

            return HttpResponseRedirect(success_url)
      
    else:
        form = ProductForm()
        attr_formset =ProductAttributeFormset(prefix='attr')
        variation_att_formset =ProductVariationAttributeFormset(prefix='varattr')
        categories_formset =ProductCategoriesFormset(prefix='cat')
    context = {'product_qs':product_qs,'form':form,'attr_formset':attr_formset,'variation_att_formset':variation_att_formset,'categories_formset':categories_formset,'title':"Add Product"}
    return render(request, template_name,context )
