from django.conf.urls import include, url
# from .views import query

from . import views

# urlpatterns = patterns('support.views',
urlpatterns = [
    url(r'^query/(?P<query_id>[-\w]+)/$', views.query, {'template_name': 'support/query.html'}, 'query'),

    url(r'^query_list_partial/$', views.query_list_partial, {'template_name': 'support/query_list_partial.html'}, 'query_list_partial'),
    url(r'^query_partial/(?P<query_id>[-\w]+)/$', views.query_partial, {'template_name': 'support/query_partial.html'}, 'query_partial'),
    url(r'^helpcenter/$', views.help_topics, {'template_name': 'support/help_centre.html'}, 'help_center'),
]
