from django.urls import path, include

from features.views import UserCreateViewSet, LoginView, CustomerDetails, ProvideLoad, LoanRepay, ApplyInterestAPI, ApplyInterestAPI

from rest_framework_simplejwt.views import TokenRefreshView


# Router Import
from rest_framework.routers import DefaultRouter

# Router Initialization
router = DefaultRouter()


router.register('create',UserCreateViewSet,basename='user-create')
router.register('provide-loan',ProvideLoad,basename='assign-loan')
urlpatterns = [
    path('user/',include(router.urls)),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path('user/login/', LoginView.as_view()),
    path("account/customer/",CustomerDetails.as_view()),
    path("account/customer/<customer_id>/",CustomerDetails.as_view()),
    path('loan/pay/',LoanRepay.as_view()),
    path('account/apply_interest/',ApplyInterestAPI.as_view()),

    
]

