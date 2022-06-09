from django.conf.urls import include, url

from . import views

urlpatterns = [
   url(r'^(?P<vendor_slug>[\w-]+)/custcredlimit/$', views.cust_cred_limit_list, {}, 'cust_cred_limit_list'),
   url(r'^(?P<vendor_slug>[\w-]+)/custcredlimit/add/$', views.add_cust_cred_limit, {}, 'add_cust_cred_limit'),
   url(r'^(?P<vendor_slug>[\w-]+)/custcredlimit/(?P<pk>\d+)/$', views.edit_cust_cred_limit, {}, 'edit_cust_cred_limit'),
   url(r'^(?P<vendor_slug>[\w-]+)/custcredlimit/(?P<pk>\d+)/delete/$', views.delete_cust_cred_limit, {}, 'delete_cust_cred_limit'),
]
