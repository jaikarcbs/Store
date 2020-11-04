import logging
from datetime import datetime

from facetednav import facetednav2
from facetednav.models import SyncSummary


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
   