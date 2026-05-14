from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
MEMBERSHIP_CHOICES = [
        ('basic', 'Basic'),
        ('half', 'Half'),
        ('full', 'Full'),
    ]
MEMBERSHIP_TIME_CHOICES = [
    ('1week', '1week'),
    ('2week', '2week'),
    ('3week', '3week'),
    ('1month', '1month'),
]
class Profile(models.Model):
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    profile_pic = models.URLField(max_length=500, blank=True, null=True)
    total_analysis = models.IntegerField(default=0)
    total_train = models.IntegerField(default=0)
    credit_analysis = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.user.username}"

def default_expiry():
    return timezone.now() + timezone.timedelta(hours=1)

class TrainedModel(models.Model):
    crypto_name = models.CharField(max_length=10) # BTC, ETH, SOL
    timeframe = models.CharField(max_length=20) # 1d, 1h, etc.
    tsym = models.CharField(max_length=10, default="USD")
    date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField(blank=False, default=default_expiry)
    results = models.JSONField()
    
    def __str__(self):
        return f"{self.crypto_name} - {self.timeframe} ({self.date.date()})"

class PendingTrainingModel(models.Model):
    crypto_name = models.CharField(max_length=10)
    timeframe = models.CharField(max_length=20)
    tsym = models.CharField(max_length=10, default="USD")
    date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField(blank=False, default=default_expiry)
    
    def __str__(self):
        return f"PENDING: {self.crypto_name} - {self.timeframe}"



class MemerShip(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='membership')
    membership_type = models.CharField(max_length=10, choices=MEMBERSHIP_CHOICES, default='basic')
    membership_name = models.CharField(max_length=10, choices=MEMBERSHIP_TIME_CHOICES, default='1week')
    date = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField(blank=False, default=timezone.now)
    
    
