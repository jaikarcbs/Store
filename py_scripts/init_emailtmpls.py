from emailtemplate.models import EmailTemplate

def run():

    tmpl_1 = EmailTemplate()
    tmpl_1.title = u'vendor registration mail to superadmin'
    tmpl_1.description = u'vendor registration'
    tmpl_1.slug = u'vendor-registration-mail-to-superadmin'
    tmpl_1.from_email = u''
    tmpl_1.to_email = u''
    tmpl_1.subject = u'vendor registration'
    tmpl_1.body = u'Hi Superadmin,<br>\r\n\r\n{{vendor}} has registered as Vendor in Example Store and awaiting for approval.\r\n\r\n<br><br>\r\nregards,<br>\r\nThe Example Store team.'
    tmpl_1.save()

    tmpl_2 = EmailTemplate()
    tmpl_2.title = u'vendor registration mail to vendor'
    tmpl_2.description = u'vendor registration mail to vendor'
    tmpl_2.slug = u'vendor-registration-mail-to-vendor'
    tmpl_2.from_email = u''
    tmpl_2.to_email = u''
    tmpl_2.subject = u'vendor registration'
    tmpl_2.body = u'Hi {{vendor}} ,<br> \r\n\r\nThanks for registering with us, your account will be activated on approval by admin. \r\nvendor admin user will be intimated by mail on approval.\r\n\r\n<br><br>\r\n\r\nregards,<br>\r\nThe Example Store team.\r\n'
    tmpl_2.save()

    tmpl_3 = EmailTemplate()
    tmpl_3.title = u'customer registration'
    tmpl_3.description = u'customer registration'
    tmpl_3.slug = u'customer-registration'
    tmpl_3.from_email = u''
    tmpl_3.to_email = u''
    tmpl_3.subject = u'Customer Registration'
    tmpl_3.body = u'Hi {{user.username}} ,<br>\r\n\r\nThanks For registering with Example Store.\r\n\r\n<br><br>\r\nregards, <br>\r\nThe Example Store team.'
    tmpl_3.save()

    tmpl_4 = EmailTemplate()
    tmpl_4.title = u'customer registration mail to superadmin'
    tmpl_4.description = u'customer registration mail to superadmin'
    tmpl_4.slug = u'customer-registration-mail-to-superadmin'
    tmpl_4.from_email = u''
    tmpl_4.to_email = u''
    tmpl_4.subject = u'new Customer Registration notification'
    tmpl_4.body = u'Hi Admin, <br>\r\n\r\ncustomer - {{user.username}} , has registered with Example Store.\r\n\r\n<br><br>\r\n\r\nregards,<br>\r\nThe Example Store team.'
    tmpl_4.save()

    tmpl_5 = EmailTemplate()
    tmpl_5.title = u'customer query notification'
    tmpl_5.description = u'customer query notification'
    tmpl_5.slug = u'customer-query-notification'
    tmpl_5.from_email = u''
    tmpl_5.to_email = u''
    tmpl_5.subject = u'customer query notification'
    tmpl_5.body = u'Hi vendoradmin,<br> \r\n\r\n{{request.user.username}} has submitted a query for order# {{query.order_id}}.\r\n\r\n<br><br>\r\nregards,<br>\r\nThe Example Store team.'
    tmpl_5.save()

    tmpl_6 = EmailTemplate()
    tmpl_6.title = u'customer query'
    tmpl_6.description = u'customer query'
    tmpl_6.slug = u'customer-query'
    tmpl_6.from_email = u''
    tmpl_6.to_email = u''
    tmpl_6.subject = u'customer query'
    tmpl_6.body = u'Hi {{request.user.username}} ,<br> \r\n\r\nyou have submitted a query for order# {{query.order_id}}. \r\n\r\n<br><br>\r\nregards,<br>\r\nThe Example Store team.'
    tmpl_6.save()

    tmpl_7 = EmailTemplate()
    tmpl_7.title = u'order confirmation'
    tmpl_7.description = u'order confirmation'
    tmpl_7.slug = u'order-confirmation'
    tmpl_7.from_email = u''
    tmpl_7.to_email = u''
    tmpl_7.subject = u'order confirmation'
    tmpl_7.body = u'{% load catalog_filters %}\r\n\r\nHi {{request.user.username}} , <br><br>\r\n\r\n\r\n\r\n{% for a in data %}\r\n\r\n\t{% with a.order as order  %}\r\n\r\n<table id="receipt" class="table table-striped">\r\n\r\n\t<caption>\r\n\t\tYour Order has been placed. Your Order Number is: {{ order.id }}.\r\n\t</caption>\r\n\r\n\t<thead>\r\n\t\t<tr>\r\n\t\t\t<th scope="col">Name</th>\r\n\t\t\t<th scope="col" class="text-right">Quantity</th>\r\n\t\t\t<th class="text-right" scope="col">Price</th>\r\n\t\t\t<th class="text-right" scope="col">Tax Percent</th>\r\n\r\n\t\t\t<th class="text-right" scope="col">Total Weight(in grams)</th>\r\n\r\n\t\t\t<th class="text-right"> Total(excl tax)</th>\r\n\t\t\t<th class="text-right"> Total Tax</th>\r\n\r\n\t\t\t<th class="text-right" scope="col">Total</th>\r\n\t\t</tr>\r\n\t</thead>\r\n\t<tfoot>\r\n\r\n\t\t{% if order.payment_method == "cod" %}\r\n\t\t\r\n\t\t<tr>\r\n\r\n\t\t\t<td colspan="7" class="text-right" style="height:30px;">\r\n\t\t\t\tCash on Delivery Charges:\r\n\t\t\t</td>\r\n\t\t\t<td  class="text-right" style="height:30px;">\r\n\t\t\t\t {{ order.cash_on_delivery_charges|currency }}\r\n\t\t\t</td>\t\t\t\t\t\r\n\t\t</tr>\r\n\t\t{% endif %}\r\n\t\t<tr>\r\n\t\t\t<td colspan="7" class="text-right" style="height:30px;">\r\n\t\t\t\tShipping Charges:\r\n\t\t\t</td>\r\n\t\t\t<td  class="text-right" style="height:30px;">\r\n\t\t\t\t {{ order.shipping_charges|currency }}\r\n\t\t\t</td>\r\n\r\n\t\t</tr>\r\n\r\n\t\t<tr>\r\n\t\t\t<td colspan="7" class="text-right" style="height:30px;">\r\n\t\t\t\tOrder Total:\r\n\t\t\t</td>\r\n\t\t\t<td  class="text-right" style="height:30px;">\r\n\t\t\t\t {{ order.total|currency }}\r\n\t\t\t</td>\r\n\t\t</tr>\r\n\t</tfoot>\r\n\t<tbody>\r\n\t\t{% for item in a.order_items %}\r\n\t\t<tr>\r\n\t\t\t<td>\r\n\t\t\t\t{% comment %}\r\n\t\t\t\t\t\r\n\t\t\t\t<a href="{{ item.get_absolute_url }}">\r\n\t\t\t\t\t{{ item.name }}\r\n\t\t\t\t</a>\r\n\t\t\t\t{% endcomment %}\r\n\r\n\t\t\t\t<a href="{% url \'catalog_product\' product_slug=item.product.slug %}?vendor_slug={{order.vendor.slug}}">\r\n\t\t\t\t\t{{ item.product.title }}\r\n\t\t\t\t</a>\r\n\t\t\t</td>\r\n\t\t\t<td class="text-right">{{ item.quantity }}</td>\r\n\t\t\t<td class="text-right">{{ item.price_excl_tax|currency }}</td>\r\n\t\t\t<td class="text-right">{{ item.tax_class_percent }}</td>\r\n\t\t\t<td class="text-right">{{ item.total_weight_in_grams }}</td>\r\n\t\t\t\r\n\t\t\t<td class="text-right">{{ item.total_excl_tax|currency }}</td>\r\n\t\t\t<td class="text-right">{{ item.total_tax_amount|currency }}</td>\r\n\r\n\t\t\t<td class="text-right">{{ item.total|currency }}</td>\r\n\t\t</tr>\r\n\t\t{% endfor %}\r\n\t</tbody>\r\n\t \r\n</table>\r\n{% endwith %}\r\n{% endfor %}\r\n\r\nregards, <br>\r\nExample Store team.\r\n'
    tmpl_7.save()

    tmpl_8 = EmailTemplate()
    tmpl_8.title = u'order notification'
    tmpl_8.description = u'order notification'
    tmpl_8.slug = u'order-notification'
    tmpl_8.from_email = u''
    tmpl_8.to_email = u''
    tmpl_8.subject = u'order notification'
    tmpl_8.body = u'Hi Admin, <br>\r\n<br>\r\n{{request.user.username}} has placed the following orders: <br>\r\n\r\norder # {{order_number}} <br>\r\n\r\n\r\nthanks, <br>\r\nExample Store team.'
    tmpl_8.save()
