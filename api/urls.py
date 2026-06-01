from django.urls import path
from . import views, training_views
from .payment import paymentView, wavehook
from .marketAPI import view as market_view
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path('auth/google/', views.google_login, name='google_login'),
    path('auth/register/', views.register_user, name='register_user'),
    path('auth/me/', views.get_user_profile, name='get_user_profile'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/update_username/', views.update_username, name='update_username'),
    path('market/is_auth_to_market_data/', market_view.is_auth_to_market_data, name='is_auth_to_market_data'),
    
    # Training Routes
    path('training/insert-trained/', training_views.insert_trained_model, name='insert_trained'),
    path('training/get-prediction/', training_views.get_prediction, name='get_prediction'),
    path('training/response-for-huggingface/', training_views.response_for_huggingface, name='response_for_huggingface'),

    # Payment Routes
    path('payment/checkout/', paymentView.create_checkout_session, name='create_checkout_session'),
    path('payment/webhook/', wavehook.stripe_webhook, name='stripe_webhook'),

    # Some useful views
    path('get-trained-models/', market_view.getTrainedModels.as_view(), name='get_trained_models'),
]
