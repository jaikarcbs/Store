from django.conf.urls import include, url
from .views import navsummary, nav

# urlpatterns = patterns('facetednav.views',
urlpatterns = [
    url(r'^navsummary/$', navsummary, {}, 'navsummary'),
    url(r'^nav/$', nav, {}, 'nav'),
]
