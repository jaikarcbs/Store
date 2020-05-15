from django.conf.urls import url

from .views import solr_index

urlpatterns = [
    url(r'^solr/$', solr_index, {'template_name': 'search/solr_index.html'}, 'search_solr'),
]
