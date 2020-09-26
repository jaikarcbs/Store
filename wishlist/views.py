import json as simplejson

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseBadRequest
from django.template.defaultfilters import striptags

from .models import Wishlist, WishlistItem
from .forms import ProductAddToWishlistForm
from catalog.models import VendorProduct
# import the logging library
import logging
from django.contrib import messages

# Get an instance of a logger
logger = logging.getLogger(__name__)


# Create your views here.
def add_to_wishlist(request):

    errors_dict={}
    if not request.user.is_authenticated:
        # Do something for authenticated users.
        # errors.append("you need to be logged in to add a product to your wishlist !")
        errors_dict['errors'] =  {'error': str("you need to be logged in to add a product to your wishlist !")}
        return HttpResponseBadRequest(simplejson.dumps(errors_dict))


    # postdata = request.POST
    form = ProductAddToWishlistForm(request.POST)

    # check if posted data is valid
    if form.is_valid():
        # get product slug from post data, return blank if empty
        # product_slug = request.POST.get('product_slug', '')
        # vendor_id = request.POST.get('vendor_id', 0)
        vendor_id = 0
        product_slug = None

        if form.cleaned_data['product_slug']:
            product_slug = form.cleaned_data['product_slug']
            vendor_id = form.cleaned_data['vendor_id']

        # if vendor_id == 0:
        #     raise "error: invalid vendor id"

        if not vendor_id  :
            logger.error("Add to wishlist : vendor_id is empty")
            raise RuntimeError("Add to wishlist : vendor_id is required !")

        if not product_slug :
            logger.error("Add to wishlist : product_slug is empty")
            raise RuntimeError("Add to wishlist : product_slug is required !")

        try:
            vendor_product = VendorProduct.objects.get(
                product__slug=product_slug, vendor_id=vendor_id, product__is_active=True, is_active=True)
            wishlist, created = Wishlist.objects.get_or_create(
                customer=request.user)

            msg = None
            if wishlist:
                if created:
                    WishlistItem.objects.create(
                        wishlist=wishlist, vendor_product=vendor_product)
                    msg="Product added to Wishlist."

                else:
                    try:

                        w=WishlistItem.objects.get(
                            wishlist=wishlist, vendor_product=vendor_product)
                        w.delete()

                        msg = "This Product removed from wishlist !"
                    except  WishlistItem.DoesNotExist:
                        WishlistItem.objects.create(
                            wishlist=wishlist, vendor_product=vendor_product)
                        msg="Product added to Wishlist."
                    except WishlistItem.MultipleObjectsReturned:
                        msg = "This Product already exists in your wishlist !"

                html = ''
                messages.add_message(request, messages.INFO, msg)

        except Exception as e:
            logger.exception("error adding product to wishlist !")
            # raise e
            errors_dict = {}
            errors_dict['errors'] = {'error' : str("Error adding product to wishlist !") }
            return HttpResponseBadRequest(simplejson.dumps(errors_dict))

        else:
            django_messages = []
            for message in messages.get_messages(request):
                django_messages.append({
                    "level": message.level,
                    "message": message.message,
                    "extra_tags": message.tags,
                })
            wishlist_items = WishlistItem.objects.filter(wishlist__customer=request.user)
            wishlist_item_count=wishlist_items.count()

            data = {}
            # data['html'] = html
            # data['success'] = True
            data['wishlist_item_count'] = wishlist_item_count
            data['messages'] = django_messages
            response = simplejson.dumps(data)
            return HttpResponse(response)

        finally:
            pass
    else:
        # html = form.errors.as_ul()
        # response = simplejson.dumps({'success': 'False', 'html': html})
        errors_dict ={}
        if form.errors:
            for error in form.errors:
                e = form.errors[error]
                errors_dict[error] = str(striptags(e))
                # errors_dict["%s-%s-%s" % (vendor_id, product_slug,error)] = str(striptags(e))

        return HttpResponseBadRequest(simplejson.dumps(errors_dict))


    # return HttpResponse(response, content_type="application/json; charset=utf-8")


@login_required
def remove_from_wishlist(request):
    context = {
        'errors': {},
        'success': True
    }
    if request.method == 'POST':
        data = request.POST
        wishlist_id = data.get("wid")
        wishlistitem_id = data.get("wi-id")

        try:
            wishlist = Wishlist.objects.get(id=wishlist_id)
            try:
                wishlist_item = WishlistItem.objects.get(id=wishlistitem_id, wishlist=wishlist)
                prod_title = wishlist_item.vendor_product.product.title
                wishlist_item.delete()
                messages.add_message(request, messages.SUCCESS, "Success. " + prod_title + "removed from wishlist.")
                context['status'] = True
            except WishlistItem.DoesNotExist:
                messages.add_message(request, messages.WARNING, "! Already removed from wishlist")
                context['status'] = True
        except Wishlist.DoesNotExist:
            messages.add_message(request, messages.ERROR, "Internal server error. Please try after some time.")
            context['status'] = False
    else:
        context['status'] = False
        messages.add_message(request, messages.ERROR, "Malformed request found.")

    django_messages = []
    for message in messages.get_messages(request):
        django_messages.append({
            "level": message.level,
            "message": message.message,
            "extra_tags": message.tags,
        })

    context['messages'] = django_messages
    response = simplejson.dumps(context)

    return HttpResponse(response)

