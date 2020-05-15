from django import forms
from .models import Query, Conversation
# from django.forms.extras.widgets import Textarea
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, ButtonHolder, Submit

from checkout.models import Order

class QueryForm(forms.ModelForm):

    class Meta:
        model = Query
        exclude = ('customer', 'status',)

    def __init__(self, *args, **kwargs):
        request_user = kwargs.pop('request_user', None)
        super(QueryForm, self).__init__(*args, **kwargs)

        self.fields['order'].queryset = Order.objects.filter(user=request_user)

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset('',

                     u'id',
                     'created',
                     'modified',
                     'customer',
                     'order',
                     'subject',
                     'status',

                     ),
            # ButtonHolder(
            #              Submit('submit', 'Submit', )
            #          )

        )


class ConversationForm(forms.ModelForm):

    class Meta:
        model = Conversation
        exclude = ('customer', 'query', 'vendoradmin',)
        widgets = {'body': forms.Textarea, }

    def __init__(self, *args, **kwargs):
        super(ConversationForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset('',

                     u'id',
                     'created',
                     'modified',
                     'query',
                     'vendoradmin',
                     'customer',
                     'body',
                     ),
            # ButtonHolder(
            #              Submit('submit', 'Submit', )
            #          )

        )
