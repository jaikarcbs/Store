import csv
import os
import io
from django.utils.encoding import force_text

from django.utils.text import slugify
from catalog.models import Brand
from django.db import transaction

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run():

	with open(os.path.join(BASE_DIR, "media_back", "brands.csv"), 'r') as csvfile:
		csv_reader = csv.DictReader(csvfile)
		line_count = 0
		rows=[]
		for row in csv_reader:
			rows.append(row)

		for row in rows:
			brand_slug = slugify(force_text(row['title']))
			rd = Brand.objects.create(title=row['title'], slug=brand_slug)
			line_count += 1



 	# file = 
  #   csvfile = file.read().decode('utf-8')
  #   reader = csv.reader(io.StringIO(csvfile), delimiter=',')