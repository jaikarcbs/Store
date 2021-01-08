from catalog.models import Subscription
from django.contrib.auth.models import User


from datetime import datetime

# ('test pack monthly', 5),
# ('test pack fortnightly', 7),
# ('mini veg weekly', 8),
# ('Test Daily', 9),
# ('test pack custom week', 10)

def run():
	user = User.objects.get(username="9741883078") 
	Subscription.objects.create(
		user=user, 
		package_id=9,
		quantity=1,
		active=True,
		frequency="daily",
		on_date=None,
		week_days = "",
		time_st=datetime.today().time(),
		time_end=datetime.today().time()
		)

	Subscription.objects.create(
		user=user, 
		package_id=8,
		quantity=1,
		active=True,
		frequency="weekly",
		on_date=None,
		week_days = "su",
		time_st=datetime.today().time(),
		time_end=datetime.today().time()
		)

	Subscription.objects.create(
		user=user, 
		package_id=10,
		quantity=1,
		active=True,
		frequency="custom_week",
		on_date=None,
		week_days = "su,sa",
		time_st=datetime.today().time(),
		time_end=datetime.today().time()
		)

	Subscription.objects.create(
		user=user, 
		package_id=7,
		quantity=1,
		active=True,
		frequency="fortnightly",
		on_date=datetime.today().date(),
		week_days = None,
		time_st=datetime.today().time(),
		time_end=datetime.today().time()
		)

	Subscription.objects.create(
		user=user, 
		package_id=5,
		quantity=1,
		active=True,
		frequency="monthly",
		on_date=datetime.today().date(),
		week_days = None,
		time_st=datetime.today().time(),
		time_end=datetime.today().time()
		)


