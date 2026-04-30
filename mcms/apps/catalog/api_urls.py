"""JSON API URLs for catalog (autocomplete etc.)."""

from django.urls import path
from . import views

urlpatterns = [
    path('autocomplete/', views.item_autocomplete, name='item-autocomplete'),
]
