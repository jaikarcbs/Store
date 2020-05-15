from django.conf.urls import url

from dental_labs.dentallab_autocomplete_helpers import LabServiceAutocomplete, ServiceAutocomplete, LabAutocomplete

urlpatterns = [
    url(r'^labservice-autocomplete/$', LabServiceAutocomplete.as_view(), {}, 'labservice-autocomplete'),
    url(r'^service-autocomplete/$', ServiceAutocomplete.as_view(), {}, 'service-autocomplete'),
    url(r'^lab-autocomplete/$', LabAutocomplete.as_view(), {}, 'lab-autocomplete'),
]