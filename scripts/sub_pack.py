import datetime
from catalog.models import Subscription
def run():
	subs = Subscription.objects.filter(package__is_active = True)
	today = datetime.date.today()
	# if subs.week_days:
	# 	tommarrow = today + datetime.timedelta(days = 1)
	tomo_package_list = []
	tomo_date = today + datetime.timedelta(days = 1)
	tom_day = tomo_date.strftime("%a")
	 
	for sub in subs:
		if sub.frequency == "daily":
			tomo_package_list.append(sub.package)
		elif (sub.frequency == "weekly" or sub.frequency == "custom_day") and tom_day in sub.week_days:
			tomo_package_list.append(sub.package)
		elif sub.frequency == "monthly" and tomo_date == sub.on_date:
			tomo_package_list.append(sub.package)
		else:
			mid_date = today + datetime.timedelta(days = 15)
			if mid_date == tomo_date:
				tomo_package_list.append(sub.package)
	print(tomo_package_list)
