import json
from functools import reduce
import operator
from django.core import serializers
from django.db.models import F, Q
from django.template.defaultfilters import striptags
from django.http import HttpResponseBadRequest, HttpResponse
from django.shortcuts import render, redirect
from django.template.context import Context, RequestContext
from .models import Query, Conversation, HelpCategory, HelpTopic
from .forms import QueryForm, ConversationForm
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from emailtemplate.models import EmailTemplate
from myutils.mail_utils import send_mail_util
from catalog.models import VendorAdminUser

import threading

from myecommshop import settings
from myecommshop.settings import EMAIL_SUPERADMIN_USER, SITE_URL
from company.models import CompanyProfile
# import the logging library
import logging

# Get an instance of a logger
logger = logging.getLogger(__name__)


@login_required
def query_list_partial(request, template_name="support/query_list_partial.html"):
    queries = Query.objects.filter(customer=request.user)

    return render(request, template_name, locals())


class QueryNotifyThread(threading.Thread):
    # Override Thread's __init__ method to accept the parameters needed:
    def __init__(self, request, email_list, query, conversation):

        self.request = request
        self.email_list = email_list
        self.query = query
        self.conversation = conversation
        threading.Thread.__init__(self)

    def run(self):
        try:
            send_customer_query_mail(self.request, self.email_list, self.query, self.conversation)
        except Exception as e:
            # raise
            logger.exception("Error sending order notify email.")
        else:
            pass
        finally:
            pass


def send_customer_query_mail(request, email_list, query, conversation):

    try:
        # pass
        send_mail_util('mailers_inline_css/query-notification.html', "Query Notification", email_list, request, {'query': query, 'conversation': conversation, 'order_id': query.order_id, 'SITE_URL': SITE_URL, 'username': request.user.username})
    except Exception as e:
        logger.exception("error while sending customer-query-notification mail")
        # raise e

    try:
        # pass
        send_mail_util('mailers_inline_css/customer-query.html', "Query", [request.user.email], request, {'query': query, 'conversation': conversation, 'order_id': query.order_id, 'SITE_URL': SITE_URL, 'username': request.user.username})
    except Exception as e:
        logger.exception("error while sending customer query mail")
        # raise e


# Create your views here.
@login_required
def query(request, query_id, template_name="support/query.html"):
    # def query(request, query_id, template_name="support/query_partial.html"):
    #company_profile = CompanyProfile.objects.first()
    if query_id is None or query_id == '0':
        query = None
        conversations = None
    else:
        query = Query.objects.select_related().get(pk=query_id)
        conversations = Conversation.objects.select_related().filter(
            query_id=query_id)

    if request.method == 'POST':
        # import pdb; pdb.set_trace()
        if query:
            form = QueryForm(request.POST, request_user=request.user, instance=query)
        else:
            form = QueryForm(request.POST, request_user=request.user)
        conv_form = ConversationForm(request.POST)

        if form.is_valid() and conv_form.is_valid():
            # TODO: wrap in transaction
            if not query:
                query_instance = form.save(commit=False)
                query_instance.customer = request.user
                query_instance.status = Query.OPEN

                query_instance.save()

                query = query_instance

            conversation = conv_form.save(commit=False)
            conversation.customer = request.user
            conversation.query = query
            conversation.save()

            vendor_admin = VendorAdminUser.objects.select_related().filter(vendor_id=query.order.vendor_id).first()
            # emailTemplates=EmailTemplate.objects.filter(slug__in= ['customer-query-notification', 'customer-query'])
            # emailTemplates_dict= dict([ (tmpl.slug, tmpl) for tmpl in emailTemplates])

            email_list = []
            if EMAIL_SUPERADMIN_USER:
                email_list = EMAIL_SUPERADMIN_USER.split(',')
            if vendor_admin:
                email_list.append(vendor_admin.user.email)
            else:
                pass
                # raise or log error saying no vendoradmin for this particular vendor

            # QueryNotifyThread(request, email_list, query,conversation).start()
            try:
                # pass
                send_mail_util('mailers_inline_css/query-notification.html', "Query Notification", email_list, request, {'query': query, 'conversation': conversation, 'order_id': query.order_id, 'SITE_URL': SITE_URL, 'username': request.user.username})
            except Exception as e:
                logger.exception("error while sending customer-query-notification mail")
                raise e

            try:
                # pass
                send_mail_util('mailers_inline_css/customer-query.html', "Query", [request.user.email], request, {'query': query, 'conversation': conversation, 'order_id': query.order_id, 'SITE_URL': SITE_URL, 'username': request.user.username})
            except Exception as e:
                logger.exception("error while sending customer query mail")
                raise e

            # msg = EmailMessage("Example Store Notifications","Hi " +query.order.vendor.contact_person +",<br>  " +request.user.username+ " has put a query for order , please login to Example Store for more details.<br><br>Sincerely,<br>The Example Store team.", EMAIL_HOST_USER, to=[query.order.vendor.email])
            # msg.content_subtype = "html"
            # msg.send()

            # query=Query.objects.select_related().get(pk= query_instance.id)
            # conversations = Conversation.objects.select_related().filter(query_id= query.id)

            return redirect(reverse('query', kwargs={'query_id': query.id}))
    else:
        if query:
            form = QueryForm(instance=query, request_user=request.user)
        else:
            form = QueryForm(request_user=request.user)

        conv_form = ConversationForm()

    return render(request, template_name, locals())


@login_required
# def query(request, query_id, template_name="support/query.html"):
def query_partial(request, query_id, template_name="support/query_partial.html"):
    #company_profile = CompanyProfile.objects.first()
    if query_id is None or query_id == '0':
        query = None
        conversations = None
    else:
        query = Query.objects.select_related().get(pk=query_id)
        conversations = Conversation.objects.select_related().filter(
            query_id=query_id)

    if request.method == 'POST':
        # import pdb; pdb.set_trace()
        if query:
            form = QueryForm(request.POST, request_user=request.user, instance=query)
        else:
            form = QueryForm(request.POST, request_user=request.user)
        conv_form = ConversationForm(request.POST)

        if form.is_valid() and conv_form.is_valid():
            # TODO: wrap in transaction
            if not query:
                query_instance = form.save(commit=False)
                query_instance.customer = request.user
                query_instance.status = Query.OPEN

                query_instance.save()

                query = query_instance

            conversation = conv_form.save(commit=False)
            conversation.customer = request.user
            conversation.query = query
            conversation.save()

            vendor_admin = VendorAdminUser.objects.select_related().filter(vendor_id=query.order.vendor_id).first()
            # emailTemplates=EmailTemplate.objects.filter(slug__in= ['customer-query-notification', 'customer-query'])
            # emailTemplates_dict= dict([ (tmpl.slug, tmpl) for tmpl in emailTemplates])

            email_list = []
            if EMAIL_SUPERADMIN_USER:

                email_list = EMAIL_SUPERADMIN_USER.split(',')

            if vendor_admin:
                email_list.append(vendor_admin.user.email)
            else:
                pass
                # raise or log error saying no vendoradmin for this particular vendor

            # QueryNotifyThread(request, email_list, query,conversation).start()

            try:
                # pass
                send_mail_util('mailers_inline_css/query-notification.html', "Query Notification", email_list, request, {'query': query, 'conversation': conversation, 'order_id': query.order_id, 'SITE_URL': SITE_URL, 'username': request.user.username})
            except Exception as e:
                logger.exception("error while sending customer-query-notification mail")
                # raise e

            try:
                # pass
                send_mail_util('mailers_inline_css/customer-query.html', "Query", [request.user.email], request, {'query': query, 'conversation': conversation, 'order_id': query.order_id, 'SITE_URL': SITE_URL, 'username': request.user.username})
            except Exception as e:
                logger.exception("error while sending customer query mail")
                # raise e

            # msg = EmailMessage("Example Store Notifications","Hi " +query.order.vendor.contact_person +",<br>  " +request.user.username+ " has put a query for order , please login to Example Store for more details.<br><br>Sincerely,<br>The Example Store team.", EMAIL_HOST_USER, to=[query.order.vendor.email])
            # msg.content_subtype = "html"
            # msg.send()

            # query=Query.objects.select_related().get(pk= query_instance.id)
            # conversations = Conversation.objects.select_related().filter(query_id= query.id)

            # return redirect(reverse('query', kwargs={'query_id': query.id}))
            return HttpResponse('OK')
        else:
            # Prepare JSON for parsing
            errors_dict = {}
            if form.errors:
                for error in form.errors:
                    e = form.errors[error]
                    errors_dict[error] = str(striptags(e))

            if conv_form.errors:
                for error in conv_form.errors:
                    e = conv_form.errors[error]
                    errors_dict[error] = str(striptags(e))

            return HttpResponseBadRequest(json.dumps(errors_dict))

    else:
        if query:
            form = QueryForm(instance=query, request_user=request.user)
        else:
            form = QueryForm(request_user=request.user)

        conv_form = ConversationForm()

    return render(request, template_name, locals())


def help_topics(request, template_name="support/help_centre.html"):
    category_id = None
    question_id = None
    search = None
    view = None
    if request.GET and 'view' in request.GET:
        view = request.GET['view']
        if view == 'CATALOG':
            category_id = request.GET['catalog']
        elif view == 'FAQ':
            question_id = request.GET['faq']
        elif view == 'SEARCH':
            search = request.GET['search']

    if category_id is not None and category_id != '' and view == 'CATALOG':
        node = HelpCategory.objects.get(id=category_id)
        child = HelpCategory.objects.add_related_count(node.get_children(), HelpTopic, 'category', 'question_counts')
        question_list = HelpTopic.objects.all().filter(category=node)
        root = node.category
        question_list = serializers.serialize('json', question_list)
        children = serializers.serialize('json', child)
        return HttpResponse(json.dumps({'root': root, 'children': children, 'question_list': question_list}),
                            content_type="application/json")
    elif view == 'RECOMMENDED_TOPICS':
        question_list = HelpTopic.objects.all().filter(popular_topic=True)
        root = "Recommended Topics"
        question_list = serializers.serialize('json', question_list)
        return HttpResponse(json.dumps({'root': root, 'children': None, 'question_list': question_list}),
                            content_type="application/json")
    elif question_id is not None and question_id != '' and view == 'FAQ':
        HelpTopic.objects.filter(id=question_id).update(view_or_read=F('view_or_read') + 1)
        return HttpResponse("success")
    elif search is not None and search != '' and view == 'SEARCH':
        query_text = search.split()
        results = HelpTopic.objects.all().filter(
            (reduce(operator.and_, (Q(question__icontains=q)for q in query_text)) |
             reduce(operator.and_, (Q(answer__icontains=q)for q in query_text))) |
            (reduce(operator.or_, (Q(question__icontains=q) for q in query_text)) |
             reduce(operator.or_, (Q(answer__icontains=q) for q in query_text)))
        )
        if not results:
            results = HelpTopic.objects.all().filter(popular_topic=True)
        results = serializers.serialize('json', results)
        root = 'Search Results'
        return HttpResponse(json.dumps({'root': root, 'children': None, 'question_list': results}),
                            content_type="application/json")
    else:
        view = None

    roots = HelpCategory.objects.add_related_count(HelpCategory.objects.root_nodes(), HelpTopic, 'category',
                                                   'question_counts', cumulative=True).exclude(category__iexact=settings.FAQ_CATEGORY).order_by('pk')
    topic_tree = []
    topic_tree = get_tree(roots)
    recommended_topics = HelpTopic.objects.all().filter(popular_topic=True)

    return render(request, template_name, locals())


def get_tree(roots):
    children = []
    for node in roots:
        child = HelpCategory.objects.add_related_count(node.get_children(), HelpTopic, 'category',
                                                       'question_counts').exclude(category__iexact=settings.FAQ_CATEGORY)
        # question_list = node.topic_set.all()
        question_list = HelpTopic.objects.all().filter(category=node)
        child_tree = get_tree(child)
        children.append((node, child_tree, question_list))
    return children
