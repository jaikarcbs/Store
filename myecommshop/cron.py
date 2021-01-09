import logging
from datetime import datetime, date, timedelta

from facetednav import facetednav2
from facetednav.models import SyncSummary

import datetime
from catalog.models import Subscription, Vendor
import collections
import datetime
from django.contrib.auth.models import User
from myutils.mail_utils import send_mail_util
from checkout.checkout2 import create_order_from_subscription

# from django.core.mail import send_mail
# from django.core.mail.message import EmailMessage
# from myecommshop.settings import EMAIL_SUPERADMIN_USER, EMAIL_HOST_USER
# from django import template
# from django.template import loader
# from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


def sync_summary_job():
    message = None
    status = 'completed'
    try:
        summary = facetednav2.sync_summary()
        message = "summary was updated successfully."
        print("summary was updated successfully.")
        SyncSummary.objects.create(message=message, status=status)
    except Exception as e:
        status = 'failed'
        print("error occurred while generating summary.")
        message = "error occurred while generating summary."
        import traceback
        traceback.print_exc()
        SyncSummary.objects.create(message=message, status=status)
        # raise e


def solr_restart_job():
    now = datetime.now()
    date_time = now.strftime("%m/%d/%Y - %H:%M:%S")
    try:
        import os
        from myecommshop import settings
        # logger.info("Solr %s: checking whether solr is running or not for every 1 mins. If not running it'll restart." %
        #             date_time)
        # print("Solr %s: checking whether solr is running or not for every 1 mins. If not running it'll restart." %
        #       date_time)
        print("Solr %s: checking..." % date_time)
        solr_restart_file = os.path.join(settings.BASE_DIR, 'myecommshop/solr_restart.sh')
        import subprocess
        subprocess.call(solr_restart_file)
    except Exception as e:
        logger.error("SolrError %s: while restarting solr... \n%s" % (date_time, e))


def solr_dataimport_job():
    now = datetime.now()
    date_time = now.strftime("%m/%d/%Y - %H:%M:%S")
    try:
        from myecommshop.settings import HAYSTACK_CONNECTIONS
        import requests
        import json
        from django.core.serializers.json import DjangoJSONEncoder

        data = {
            "command": "full-import",
            "verbose": "false",
            "clean": "false",
            "commit": "true",
            # don't use debug, it takes more time to respond
            # "debug":"true",
            "core": "dmp_live",
            "entity": "vendor_product",
            # no need these two parameters
            # "start":0,
            # "rows":100000,
            "commitwithin": 100,
            "name": "dataimport"
        }

        url_dict = HAYSTACK_CONNECTIONS.get('default')
        url = url_dict.get('URL')

        request_url = '/dataimport'

        # full_url = "http://localhost:8983/solr/dmp_live/dataimport?command=full-import&commit=true&commitwithin=100"
        # status_url = "http://127.0.0.1:8983/solr/dmp_live/dataimport?_=&command=status&indent=on&wt=json"
        full_url = url + request_url
        # status_url = full_url

        params = {
            "_": "",
            "indent": "on",
            "wt": "json"
        }

        # status_params = {
        #     "_": "",
        #     "indent": "on",
        #     "command": "status",
        #     "wt": "json"
        # }

        headers = {'content-type': "application/json"}

        response = requests.post(full_url, data=json.dumps(data, cls=DjangoJSONEncoder), params=params, headers=headers)
        # status_response = requests.get(status_url, params=status_params, headers=headers)

        data = json.loads(response.content)
        # status_data = json.loads(status_response.content)

        print("SolrDataImport %s: dataimport request... \n%s" % (date_time, data))
        # print("SolrDataImport %s: status... \n%s" % (date_time, status_data))
        logger.info("SolrDataImport %s: dataimport request... \n%s" % (date_time, data))
        # logger.info("SolrDataImport %s: status... \n%s" % (date_time, status_data))

        # data = json.loads(response.content)
    except Exception as e:
        logger.error("SolrError %s: while importing data from mysql... \n%s" % (date_time, e))





def pro_notify_to_vendor():
    # print('baal')

    v_eml_without_null_value = [] 
    v_name = []
    v_eml = [] 
    pr_id = []
    pr_price = []
    v_product_img = []
    product_name = []
    v_product_qty = []

    v_idd = []

    detail_dic = {}
    record = []

    a = ProductStockSummary.objects.values('quantity', 'vendor_product', 'vendor_product_id' , 'vendor_product__threshold_qty' ) 

    for k in a: 
        if (k['vendor_product__threshold_qty'] != None):
            pr_id.append(k['vendor_product_id'])
    # print('basdfasdf') 

    vendor_id = Vendor.objects.all()
    for v_id in vendor_id:
        v_idd.append(v_id.id)

    for pr in pr_id:
        vv = VendorProduct.objects.get(id = pr)
        vender_detai = {'vendor_id' : vv.vendor.id, 'pri' :  vv.price_incl_tax, 'emai': vv.vendor.email, 'ven_name' : vv.vendor.title, 'pro_img': vv.product.image, 'pro_qty' :vv.product.quantity, 'product_name' : vv.product.title}
        record.append(vender_detai)
        detail_dic[vv.vendor.id]=record

    fina = []
    for se, v in detail_dic.items():
        for af in v:
            for ag in v:
                v_eml_without_null_value = ag['emai']

                try:
                    logger.error("product notification to vendor")
                    if v_eml_without_null_value:
                        context = {'vender_title': ag['ven_name'], 'product_img' : ag['pro_img'], 'product_price' :ag['pri'], 'product_title': ag['product_name'], 'product_qty' : ag['pro_qty']}
                        print(context, "hhhhhh")
                        send_mail_utill('mailers_inline_css/stock_notify_to_vendor.html', 'notify to vendor',[v_eml_without_null_value], context)
                except Exception as e:
                    # log errors to log file
                    logger.exception("error while sending product notification email to vendor.")
                    print(ag['ven_name'],e )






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
        # print(e, 'errorrrrrrrr')
        logger.exception("Error sending mail.")



def sitemap_cron():
    logger.exception("running sitemap cron job.")
    print("running sitemap cron job.")
    try:
        from scripts import sitemap_gen
        sitemap_gen.run()
        logger.exception("generated sitemap.")
        print("generated sitemap.")
    except Exception as e:
        logger.exception("Error while generating sitemap.")



def serve_subscriptions():
    print(datetime.date.today(), "checking subscriptions now-------------")
    vendor = Vendor.objects.filter(status="approved").first()
    vendor_id = vendor.id
    subs = Subscription.objects.filter(package__is_active = True)
    today = datetime.date.today()
    
    tomo_package_list = []
    tomo_date = today + datetime.timedelta(days = 1)
    tom_day = tomo_date.strftime("%a")[:2]
    tom_day = tom_day.lower()
    sub_package_dict = collections.defaultdict(list)
    prepare_package_dict = collections.defaultdict(list)
    for sub in subs:

        if sub.frequency == "daily":
            sub_package_dict[sub.user.username].append(sub.package)
            tomo_package_list.append(sub.package)
        elif (sub.frequency == "weekly" or sub.frequency == "custom_week") and tom_day in sub.get_weekdays():
            tomo_package_list.append(sub.package)
            sub_package_dict[sub.user.username].append(sub.package)
        elif sub.frequency == "monthly" and tomo_date == sub.on_date:
            tomo_package_list.append(sub.package)
            sub_package_dict[sub.user.username].append(sub.package)
        else:
            if sub.on_date:
                date_diff = tomo_date - sub.on_date
                is_mid_date = date_diff.days % 15
                if is_mid_date == 0:
                    sub_package_dict[sub.user.username].append(sub.package)
                    tomo_package_list.append(sub.package)

    print("create order from these package information")
    for username , sub_packages in sub_package_dict.items():
        print(username)
        # create_order_from_subscription(username)
        print("------------------------------------------")
        user_prepare_package_dict = collections.defaultdict(list)
        for idx,sub_package in enumerate(sub_packages):
            idx_str = "%s)" %idx
            print("    ", idx_str, sub_package)
            
            for index, prod_id in enumerate(sub_package.get_prod_ids()):
                user_prepare_package_dict[prod_id].append(1)
            for index, prod_id in enumerate(sub_package.get_product_name_pids()):
                index_str = "%s)" %index
                prepare_package_dict[prod_id].append(1)

                print("        ", index_str, prod_id)
        email = User.objects.get(username=username).email
        context =  {'username': username, 'sub_packages':sub_packages }

        try:
            send_mail_util('mailers/package_subscription.html', "Convertion of Subscription to order Notification", [email], None, context)
            print("mail sent")
        except Exception as e:
            print("error while sending account confirmation mail to customer", e)
        user_prepare_package_dict_new = {}

        for k, vs in user_prepare_package_dict.items():
            user_prepare_package_dict_new[k]=len(vs)
        try:
            # pass
            order, order_items = create_order_from_subscription(username, user_prepare_package_dict_new, vendor_id)
        except Exception as e:
            raise e

    print("list to store admin to prepare-----------------")
    list_to_prepare = []
    for prod, list_for_counts in prepare_package_dict.items():
        print(prod, len(list_for_counts))
        list_to_prepare.append((prod,len(list_for_counts) ))

    # email = User.objects.get(username=username).email
    context =  {'username': "username", 'list_to_prepare':list_to_prepare }

    try:
        send_mail_util('mailers/admin_subscription.html', "Convertion of Subscription to order Notification", ["ashwinkumarmr11@gmail.com"], None, context)
        print("mail sent")
    except Exception as e:
        print("error while sending account confirmation mail to vendor", e)
      