from checkout.models import Order

def run():
    # order_dict = {}
    # order_qs = Order.objects.all()
    Order.objects.filter(visible_to_vendor=False).update(visible_to_vendor=True)

  