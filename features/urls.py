from django.urls import path, include

from features.views import UserCreateViewSet, LoginView, CustomerDetails


# Router Import
from rest_framework.routers import DefaultRouter

# Router Initialization
router = DefaultRouter()


router.register('create',UserCreateViewSet,basename='user-create')

urlpatterns = [
    path('user/',include(router.urls)),
    path('user/login/', LoginView.as_view()),
    path("account/customer/",CustomerDetails.as_view()),
    path("account/customer/<customer_id>/",CustomerDetails.as_view()),

]

