from django.urls import path
from . import views

urlpatterns = [
    path("register/", views.register),
    path("login/", views.login),
    path("products/create/", views.create_product),
    path("products/", views.list_products),
    path("orders/create/", views.create_order),
    path("payments/razorpay/", views.razorpay_pay),
]
