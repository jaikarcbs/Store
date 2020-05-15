# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.shortcuts import render

from dental_labs.forms import CheckoutForm


def form_access(request):
    form = CheckoutForm(request.POST)
    if form.is_valid():
        pass
    return render(request, 'dental_lab.html', {'form': form})
