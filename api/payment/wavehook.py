import stripe
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User
from django.conf import settings
from django.utils import timezone
from api.models import MemerShip

@csrf_exempt
def stripe_webhook(request):
    print("\n[STRIPE WEBHOOK] Webhook triggered")
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    endpoint_secret = getattr(settings, 'STRIPE_WEBHOOK_SECRET', None)

    print(f"[STRIPE WEBHOOK] Headers received: {list(request.META.keys())[:10]}...") # Log first few keys to avoid spam
    print(f"[STRIPE WEBHOOK] Signature found: {'Yes' if sig_header else 'No'}")
    print(f"[STRIPE WEBHOOK] Webhook secret found in settings: {'Yes' if endpoint_secret else 'No'}")
    print(f"[STRIPE WEBHOOK] Raw payload length: {len(payload)} bytes")

    if not sig_header:
        print("[STRIPE WEBHOOK ERROR] Missing Stripe signature header")
        return HttpResponse(status=400)
    
    if not endpoint_secret:
        print("[STRIPE WEBHOOK ERROR] Missing STRIPE_WEBHOOK_SECRET in settings")
        return HttpResponse(status=400)

    try:
        print("[STRIPE WEBHOOK] Event verification started")
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
        print("[STRIPE WEBHOOK] Event verified successfully")
    except ValueError as e:
        print(f"[STRIPE WEBHOOK ERROR] Invalid payload: {e}")
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError as e:
        print(f"[STRIPE WEBHOOK ERROR] Invalid signature: {e}")
        return HttpResponse(status=400)
    except Exception as e:
        print(f"[STRIPE WEBHOOK ERROR] Unexpected verification error: {e}")
        return HttpResponse(status=400)

    print(f"[STRIPE WEBHOOK] Event type received: {event['type']}")

    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        metadata = session.get('metadata', {}) if isinstance(session, dict) else getattr(session, 'metadata', {})
        user_id = metadata.get('user_id') if isinstance(metadata, dict) else getattr(metadata, 'user_id', None)
        membership_type = metadata.get('membership_type') if isinstance(metadata, dict) else getattr(metadata, 'membership_type', None)
        membership_name = metadata.get('membership_name') if isinstance(metadata, dict) else getattr(metadata, 'membership_name', None)

        print(f"[STRIPE WEBHOOK] Checkout session data: user_id={user_id}, type={membership_type}, name={membership_name}")

        if not user_id:
            print("[STRIPE WEBHOOK ERROR] No user_id in metadata")
            return HttpResponse(status=400)

        try:
            print(f"[STRIPE WEBHOOK] Membership update process started for user_id={user_id}")
            user = User.objects.get(id=user_id)
            
            # Map duration to days
            duration_map = {
                '1week': 7,
                '2week': 14,
                '3week': 21,
                '1month': 30
            }
            days = duration_map.get(membership_name, 7)
            
            # Update or create membership
            membership, created = MemerShip.objects.get_or_create(user=user)
            membership.membership_type = membership_type
            membership.membership_name = membership_name
            membership.expiry_date = timezone.now() + timezone.timedelta(days=days)
            membership.save()
            
            # Update user credits
            credit_map = {
                'basic': 2,
                'half': 15,
                'full': 30
            }
            credits = credit_map.get(membership_type, 0)
            user.profile.credit_analysis= credits
            user.profile.save()
            
            print(f"[STRIPE WEBHOOK SUCCESS] Membership updated for user {user.username} ({membership_type} - {membership_name})")
        except User.DoesNotExist:
            print(f"[STRIPE WEBHOOK ERROR] User with ID {user_id} not found")
            return HttpResponse(status=400)
        except Exception as e:
            print(f"[STRIPE WEBHOOK ERROR] Error processing database update: {e}")
            return HttpResponse(status=500)

    print("[STRIPE WEBHOOK] Final webhook success response sent")
    return HttpResponse(status=200)