import stripe
from django.conf import settings
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from api.models import MemerShip
from django.utils import timezone

stripe.api_key = settings.STRIPE_SECRET_KEY

# Pricing configuration (example)
PRICES = {
    '1week': 1000,   # Rs 250 (Example: Using values closer to frontend)
    '2week': 1800,
    '3week': 2500,
    '1month': 3000,
}

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_checkout_session(request):
    try:
        user = request.user
        membership_type = request.data.get('membership_type', 'half') # basic, half, full
        membership_name = request.data.get('membership_name', '1week') 

        # Check existing membership
        membership = MemerShip.objects.filter(user=user).first()
        if membership and membership.membership_type != 'basic':
            if membership.expiry_date > timezone.now():
                return JsonResponse({'error': 'You are already a member, let it expire first'}, status=400)
        
        price_amount = PRICES.get(membership_name, 1000)
        
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[
                {
                    'price_data': {
                        'currency': 'usd',
                        'product_data': {
                            'name': f'CryptMorrow {membership_type.capitalize()} Membership ({membership_name})',
                        },
                        'unit_amount': price_amount,
                    },
                    'quantity': 1,
                },
            ],
            mode='payment',
            success_url=f"{settings.FRONTEND_URL}/payment/sucess",
            cancel_url=f"{settings.FRONTEND_URL}/payment/cancel",
            metadata={
                'user_id': user.id,
                'membership_type': membership_type,
                'membership_name': membership_name,
            },
        )
        return JsonResponse({'url': checkout_session.url})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)