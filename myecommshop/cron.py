import logging
from datetime import datetime

from facetednav import facetednav2
from facetednav.models import SyncSummary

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
