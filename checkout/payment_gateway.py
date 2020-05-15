import requests

from myecommshop.settings import PAYMENT_GATEWAY_TEST_URL, TEST_MERCHANT_KEY, TEST_MERCHANT_SALT
from myecommshop.settings import PAYMENT_GATEWAY_PROD_URL, PROD_MERCHANT_KEY, PROD_MERCHANT_SALT
from myecommshop.settings import HASH_SEQUENCE

import hashlib

def redirect_to_test_payment_gateway(post_dict):

	# salt = TEST_MERCHANT_SALT
	# key = TEST_MERCHANT_KEY

	# txnid= post_dict["txnid"]
	# amount= post_dict["amount"]
	# productInfo= post_dict["productinfo"]
	# firstName= post_dict["firstname"]
	# phone= post_dict["phone"]
	# email= post_dict["email"]

	success_url = ""
	failure_url = ""

	post_dict["surl"]= success_url
	post_dict["furl"]= failure_url
	post_dict["service_provider"]=  "payu_paisa"

	hash_dict = dict(post_dict)
	hash_dict["key"] = TEST_MERCHANT_KEY
	hash_dict["salt"] = TEST_MERCHANT_SALT

    # myremotepost.Add("surl", "http://localhost:3271/Return/Return");//Change the success url here depending upon the port number of your local system.
    # myremotepost.Add("furl", "http://localhost:3271/Return/Return");//Change the failure url here depending upon the port number of your local system.
    # hashString = key + "|" + txnid + "|" + amount + "|" + productInfo + "|" + firstName + "|" + email + "|||||||||||" + salt;


	string_to_hash = HASH_SEQUENCE % hash_dict
	
	# print HASH_SEQUENCE
	# print hash_dict

	# print string_to_hash
	hash_object = hashlib.sha512(string_to_hash)
	hex_dig = hash_object.hexdigest()
	# print(hex_dig)

	post_dict["hash"] = hex_dig

    # //string hashString = "3Q5c3q|2590640|3053.00|OnlineBooking|vimallad|ladvimal@gmail.com|||||||||||mE2RxRwx";
    # string hash = Generatehash512(hashString);
    # myremotepost.Add("hash", hash);

	r = requests.post(PAYMENT_GATEWAY_TEST_URL, data = post_dict)
	





# 18
# down vote
# accepted
# I suggest the following approach. In your Django view/template return form to the browser with all the parameters that you want to post as hidden form elements. As soon as the form loads the JavaScript will submit (POST) form to where ever you want.

# View:

# from django.shortcuts import render_to_response

# def view(request):
#     return render_to_response('test.html', { 'foo': 123, 'bar': 456 })
# Template:

# <html>
# <head>
#     <title>test</title>
#      <script type="text/javascript">
#      function load()
#      {
#           window.document.test.submit();
#           return;
#      }
#      </script>
# </head>
# <body onload="load()">
# <form name="test" method="post" action="http://www.example.com">
#     <input type="hidden" name="foo" value={{ foo }} />
#     <input type="hidden" name="bar" value={{ bar }} />
# </form>
# </body>
# </html>