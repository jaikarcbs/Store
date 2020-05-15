from django.conf import settings
from checkout.models import Order
import datetime
import itertools
import decimal
from myutils.decimal_utils import round_decimal
from dashing.widgets import ListWidget


class TotalSalesForTodayWidget(ListWidget):
    title = 'Today\'s Sales'
    moreInfo = ''

    def get_data(self):
        orders_qs = Order.objects.filter(order_date__gte=datetime.date.today()).order_by('shipping_city_name')
        grouped = itertools.groupby(orders_qs, lambda order: order.shipping_city_name)

        orders_by_city = [(city,
                           reduce(lambda x, y: round_decimal(x + y),
                                  map(lambda x: x.order_total, list(orders_in_this_city))))
                          for city, orders_in_this_city in grouped]
        return [{'label': x, 'value': str(y)} for x, y in orders_by_city]


class ThisMonthsSalesWidget(ListWidget):
    title = 'This Month\'s Sales'
    moreInfo = ''

    def get_data(self):
        orders_qs = Order.objects.all().order_by('shipping_city_name')
        # orders_qs = Order.objects.filter(order_date__gte=datetime.date.today())
        grouped = itertools.groupby(orders_qs, lambda order: order.shipping_city_name)
        orders_by_city = [(city,
                           reduce(lambda x, y: round_decimal(x + y),
                                  map(lambda x: x.order_total, list(orders_in_this_city))))
                          for city, orders_in_this_city in grouped]
        return [{'label': x, 'value': str(y)} for x, y in orders_by_city]
