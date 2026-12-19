from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='index'),
    path('version/', views.version, name='version'),
]
