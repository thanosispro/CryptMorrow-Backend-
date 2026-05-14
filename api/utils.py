from django.utils import timezone
from .models import MemerShip

def get_membership_status(user):
    """
    Unified utility to retrieve the current membership status of a user.
    Handles expiration logic and fallback to 'basic'.
    """
    if not user.is_authenticated:
        return {
            'membership_type': 'basic',
            'membership_name': 'none',
            'expiry_date': None,
            'is_active': False
        }
    
    try:
        # We use the 'membership' related_name defined in the model
        membership = user.membership
        now = timezone.now()
        
        # Check if expired
        is_active = membership.expiry_date > now
        
        if is_active:
            return {
                'membership_type': membership.membership_type,
                'membership_name': membership.membership_name,
                'expiry_date': membership.expiry_date,
                'is_active': True
            }
        else:
            return {
                'membership_type': 'basic', # Expired goes back to basic
                'membership_name': 'expired',
                'expiry_date': membership.expiry_date,
                'is_active': False
            }
            
    except Exception:
        # No membership record found, default to basic
        return {
            'membership_type': 'basic',
            'membership_name': 'none',
            'expiry_date': None,
            'is_active': False
        }
