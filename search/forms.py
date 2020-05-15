from .models import SearchTerm
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, ButtonHolder, Submit

from django import forms
from haystack.forms import ModelSearchForm, FacetedSearchForm
from haystack.forms import SearchForm as SearchForm2
from catalog.models import Vendor
from django import forms


class SearchForm(forms.ModelForm):

    class Meta:
        fields = '__all__'
        model = SearchTerm

    def __init__(self, *args, **kwargs):
        super(SearchForm, self).__init__(*args, **kwargs)
        default_text = 'Search'
        self.fields['q'].widget.attrs['value'] = default_text
        self.fields['q'].widget.attrs[
            'onfocus'] = "if (this.value=='" + default_text + "') this.value = ''"
        self.fields['q'].css = "form-control"
        self.fields['q'].widget.attrs['size'] = "33"

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.form_show_labels = False

    include = ('q',)


# class DateRangeSearchForm(SearchForm2):
#     start_date = forms.DateField(required=False)
#     end_date = forms.DateField(required=False)

#     def search(self):
#         # First, store the SearchQuerySet received from other processing.
#         sqs = super(DateRangeSearchForm, self).search()

#         if not self.is_valid():
#             return self.no_query_found()

#         # Check to see if a start_date was chosen.
#         if self.cleaned_data['start_date']:
#             sqs = sqs.filter(pub_date__gte=self.cleaned_data['start_date'])

#         # Check to see if an end_date was chosen.
#         if self.cleaned_data['end_date']:
#             sqs = sqs.filter(pub_date__lte=self.cleaned_data['end_date'])

#         return sqs


class MyFacetedNavSearchForm(FacetedSearchForm):

    vendor = forms.ModelChoiceField(queryset=Vendor.objects.filter(status='approved'), required=False, widget=forms.RadioSelect)

    category = forms.CharField(required=False)
    brand = forms.CharField(required=False)
    nav_type = forms.CharField(required=False)

    def __init__(self, *args, **kwargs):
        super(MyFacetedNavSearchForm, self).__init__(*args, **kwargs)


class MyFacetForm(forms.Form):
    # TODO: Define form fields here
    def __init__(self, *args, **kwargs):

        self.facets = kwargs.pop('facets')

        super(MyFacetForm, self).__init__(*args, **kwargs)

        self.category_fields = ()

        for facet_key, facet_lst in self.facets:
            if facet_key == 'product_categories':
                for facet_value, facet_count in facet_lst:

                    self.fields[''] = forms.CharField()


class MySearchForm(SearchForm2):
    pass
    # def search(self):
    #     if not self.is_valid():
    #         return self.no_query_found()

    #     if not self.cleaned_data.get('q'):
    #         return self.no_query_found()

    #     sqs = self.searchqueryset.auto_query(self.cleaned_data['q'], fieldname='product_title')

    #     if self.load_all:
    #         sqs = sqs.load_all()

    #     # print sqs
    #     # for q in sqs:
    #     #     print q

    #     return sqs
