from catalog.models import ProductStockSummary, VendorProduct
import logging
from myutils.mail_utils import send_mail_util

import schedule
import time






from django.core.mail import send_mail
from django.core.mail.message import EmailMessage
from myecommshop.settings import EMAIL_SUPERADMIN_USER, EMAIL_HOST_USER
from django import template
from django.template import loader
from django.template.loader import render_to_string

from django.utils.html import strip_tags

# from weasyprint import HTML
import logging
logger = logging.getLogger(__name__)


def send_mail_utill(template_name, subject, to_list, context_dict, bcc_list=None):

    try:
        html_content = render_to_string(template_name, context=context_dict)
   

        from_email = EMAIL_HOST_USER


        to = to_list

        if bcc_list:
            to.extend(bcc_list)

        result = send_mail(
            subject,
            html_content,
            from_email,
            to,

            fail_silently=False,
            html_message=html_content,
        )

        if result:
            logger.error("mail sent successfully")
        else:
            logger.error("mail send failed")

    except Exception as e:
        # raise
        logger.exception("Error sending mail.")
    else:
        pass
    finally:
        pass









from catalog.models import Vendor

logger = logging.getLogger(__name__)
def pro_notify_to_vendor():

    v_eml_without_null_value = [] 
    v_name = []
    v_eml = [] 
    pr_id = []
    pr_price = []
    v_product_img = []
    product_name = []
    v_product_qty = []

    v_idd = []

    a = ProductStockSummary.objects.values('quantity', 'vendor_product', 'vendor_product_id' , 'vendor_product__threshold_qty' ) 

    for k in a: 
     if (k['quantity'] > k['vendor_product__threshold_qty']):
        pr_id.append(k['vendor_product_id']) 

    vendor_id = Vendor.objects.all()
    for v_id in vendor_id:
        v_idd.append(v_id.id)
    # v_idd = list(set(v_idd))
    print(v_idd,'hhhhhhh')

    for pr in pr_id:
        vv = VendorProduct.objects.get(id = pr)
        pr_price.append(vv.price_incl_tax)
        v_eml.append(vv.vendor.email)
        v_name.append(vv.vendor.title)
        product_name.append(vv.product.title)
        v_product_qty.append(vv.product.quantity)
        v_product_img.append(vv.product.image)



    # v_name = list(set(v_name))
    # v_eml = list(set(v_eml))
    for string in v_eml:
        if (string != ""):
            v_eml_without_null_value.append(string) 
            
    context = {'vender_title': v_name, 'product_img' : v_product_img, 'product_price' :pr_price, 'product_title': product_name, 'product_qty' : v_product_qty}

    v_eml_without_null_value = list(set(v_eml_without_null_value))
    print(v_eml_without_null_value,'v_eml_without_null_value')
    try:
        logger.error("product notification to vendor")
        for eml in v_eml_without_null_value:
            send_mail_utill('mailers_inline_css/stock_notify_to_vendor.html', 'notify to vendor',[eml],context)
    except Exception as e:
        # log errors to log file
        logger.exception("error while sending product notification email to vendor.")


# schedule.every(10).minutes.do(pro_notify_to_vendor)

# while (1):
#     schedule.run_pending()
#     time.sleep(1)


def run():
    print('balaaa')
    pro_notify_to_vendor()

