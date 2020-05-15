from django.conf.urls import url

from executive.views import register_confirm

urlpatterns = [
    url(r'^accounts/confirm/(?P<activation_key>\w+)', register_confirm, {}, 'executive_register_confirm'),
]
