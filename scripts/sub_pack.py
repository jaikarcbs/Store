import datetime
from catalog.models import Subscription
import collections

def run():
	subs = Subscription.objects.filter(package__is_active = True)
	today = datetime.date.today()
	
	tomo_package_list = []
	tomo_date = today + datetime.timedelta(days = 1)
	tom_day = tomo_date.strftime("%a")[:2]
	tom_day = tom_day.lower()
	sub_package_dict = collections.defaultdict(list)
	 
	for sub in subs:

		if sub.frequency == "daily":
			sub_package_dict[sub.user.username].append(sub.package)
			tomo_package_list.append(sub.package)
		elif (sub.frequency == "weekly" or sub.frequency == "custom_week") and tom_day in sub.get_weekdays():
			tomo_package_list.append(sub.package)
			sub_package_dict[sub.user.username].append(sub.package)
		elif sub.frequency == "monthly" and tomo_date == sub.on_date:
			tomo_package_list.append(sub.package)
			sub_package_dict[sub.user.username].append(sub.package)
		else:
			if sub.on_date:
				date_diff = tomo_date - sub.on_date
				is_mid_date = date_diff.days % 15
				if is_mid_date == 0:
					sub_package_dict[sub.user.username].append(sub.package)
					tomo_package_list.append(sub.package)

	print(sub_package_dict)
