
import json
import logging
import requests



class SendSms:

    def __init__(self):

        self.send_sms_url = "https://api-mapper.clicksend.com/http/v2/send.php"

        self.headers = {
            'Content-Type': "application/json"
        }

    def send_sms(self, ph_no, sms_msg):

        data = {

	        "username" : 'info@infotribo.com',
			"key" : '98uJqTEPJQKNGkw$',
			"to" : ph_no,
			"senderid" : senderid,
			"message" : sms_msg,
	        }



        response = requests.post(self.send_sms_url, headers=self.headers, data=data)
        # self.data = response.content

  		# username=myusername&key=1234-I3U2RN34IU-43UNG&to=61411111111,61422222222,61433333333&senderid=example&message=testing
		# --data-binary "username=info@infotribo.com&key=9893FDF1-F2AF-0AC9-F1FC-79F4FFD42B36&to=61411111111,64122222222,61433333333&senderid=example&message=testing" \

	# message_response = {

	# '0000':	'Success',
	# '2006':	'Missing credentials',
	# '2007':	'Account not activated',
	# '2015':	'Invalid recipient',
	# '2016':	'Throttled',
	# '2017':	'Invalid sender id',
	# '2018':	'Low credit',
	# '2022':	'Invalid credentials',
	# '2051':	'Empty message',
	# '2052':	'Too many recipients',
	# '2100-2199':	'Internal error',
	# }



	# Message added to queue OK.
	# Not enough information has been supplied for authentication. Please ensure that your Username and Unique Key are supplied in your request.
	# Your account has not been activated.
	# The destination mobile number is invalid.
	# Identical message already sent to this recipient. Please try again in a few seconds.
	# Invalid Sender ID. Please ensure Sender ID is no longer than 11 characters (if alphanumeric), and contains no spaces.
	# You have reached the end of your message credits. You will need to purchase more message credits.
	# Your Username or Unique Key is incorrect.
	# Message is empty.
	# Too many recipients.
	# Internal error.

    # response = request.get('https://api-mapper.clicksend.com/http/v2/send.php')