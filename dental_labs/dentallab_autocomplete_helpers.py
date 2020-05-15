from dal import autocomplete
from django.forms import ModelChoiceField

from dental_labs.models import LabService, LabAdminUser, Service, Lab


class LabServiceAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        # Don't forget to filter out results depending on the visitor !
        if not self.request.user.is_authenticated:
            return LabService.objects.none()

        qs = LabService.objects.all().select_related('service').prefetch_related('lab')

        if self.request.user.is_superuser:
            # return qs
            pass
        elif self.request.user.is_staff:
            lab_admin_user = LabAdminUser.objects.get(user=self.request.user)
            qs = qs.filter(lab_id=lab_admin_user.lab_id)

        if self.q:
            qs = qs.filter(service__title__icontains=self.q)

        return qs


class ServiceAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        # Don't forget to filter out results depending on the visitor !
        if not self.request.user.is_authenticated:
            return Service.objects.none()

        qs = Service.objects.all().select_related()

        if self.q:
            qs = qs.filter(title__icontains=self.q)

        return qs


class LabAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        # Don't forget to filter out results depending on the visitor !
        if not self.request.user.is_authenticated:
            return Lab.objects.none()

        qs = Lab.objects.all().select_related()

        if self.q:
            qs = qs.filter(title__icontains=self.q)

        return qs


class LabServiceChoiceField(ModelChoiceField):
    def label_from_instance(self, obj):
        return obj.get_title()
