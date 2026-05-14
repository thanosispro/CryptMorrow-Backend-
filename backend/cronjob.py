from api.models import Profile

def reset_credit_daily():
    Profile.objects.filter(user__membership__membership_type='full').update(credit_analysis=30)
    Profile.objects.filter(user__membership__membership_type='half').update(credit_analysis=15)
    Profile.objects.filter(user__membership__membership_type='basic').update(credit_analysis=2)
    
    print("User credits reset successfully based on membership types.")