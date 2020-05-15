from django.conf.urls import url

from myutils.views import get_ui_modal, app_download

urlpatterns = [
    url(r'^ui_modal/$', get_ui_modal, {'template_name': 'myutils/d_modal_template.html'}, 'd_modal_template'),
    url(r'^app_download/$', app_download, {'template_name': 'myutils/application_download.html'}, 'app_download'),

]
