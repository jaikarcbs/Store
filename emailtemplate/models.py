from django.db import models
from django_extensions.db.models import  TitleSlugDescriptionModel

# Create your models here.
class EmailTemplate( TitleSlugDescriptionModel):

	from_email = models.CharField( max_length=255, blank=True, null=True)
	to_email = models.CharField( max_length=255, blank=True, null=True)
	subject = models.CharField( max_length=255)
	body = models.TextField()

	class Meta:
		verbose_name = "EmailTemplate"
		verbose_name_plural = "EmailTemplates"

	def __str__(self):
		return self.title
    