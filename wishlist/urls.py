from django.conf.urls import url

from .views import add_to_wishlist, remove_from_wishlist

# urlpatterns = patterns('wishlist.views',
urlpatterns = [
    url(r'^product/add/$', add_to_wishlist),
    url(r'^product/remove/$', remove_from_wishlist, name='remove_wishlist_item'),

]
