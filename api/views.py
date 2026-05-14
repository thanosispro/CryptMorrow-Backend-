import json
import urllib.request
import pandas as pd
import numpy as np
from django.conf import settings
from django.contrib.auth.models import User
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction
from django.core.exceptions import MultipleObjectsReturned, ValidationError
from .utils import get_membership_status
from .models import Profile, MemerShip

def verify_google_token(token):
    try:
        url = f"https://oauth2.googleapis.com/tokeninfo?id_token={token}"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
            if data.get('aud') == getattr(settings, 'GOOGLE_CLIENT_ID', None):
                return data
            elif getattr(settings, 'GOOGLE_CLIENT_ID', None) == "":
                # Fallback if env is empty for development
                return data
    except Exception as e:
        print("Token verification failed:", e)
    return None

@api_view(['POST'])
@permission_classes([AllowAny])
def google_login(request):
    token = request.data.get('token')
    if not token:
         return JsonResponse({'error': 'No token provided'}, status=400)
    
    google_data = verify_google_token(token)
    if not google_data:
         return JsonResponse({'error': 'Invalid token'}, status=400)
    
    email = google_data.get('email')
    
    try:
        user = User.objects.get(email=email)
        # Ensure Profile exists
        profile, created = Profile.objects.get_or_create(user=user)
        if created:
            profile.profile_pic = google_data.get('picture', '')
            profile.save()
            
        m_data = get_membership_status(user)
        refresh = RefreshToken.for_user(user)
        return JsonResponse({
            'status': 'success',
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': {
                'username': user.username,
                'email': user.email,
                'membership_type': m_data['membership_type'],
                'membership_name': m_data['membership_name'],
                'expiry_date': m_data['expiry_date'],
                'profile_pic': profile.profile_pic or '',
                'total_analysis': profile.total_analysis,
                'total_train': profile.total_train,
                'credit_analysis': profile.credit_analysis
            }
        })
    except MultipleObjectsReturned:
        return JsonResponse({'error': 'Multiple accounts found with this email. Please contact support.'}, status=400)
    except User.DoesNotExist:
        # User needs to register
        return JsonResponse({
            'status': 'needs_username',
            'email': email,
            'name': google_data.get('name', ''),
            'picture': google_data.get('picture', '')
        })

@api_view(['POST'])
@permission_classes([AllowAny])
def register_user(request):
    email = request.data.get('email')
    name = request.data.get('name')
    username = request.data.get('username')
    picture = request.data.get('picture', '')

    if not all([email, username]):
        return JsonResponse({'error': 'Missing required fields'}, status=400)

    try:
        with transaction.atomic():
            if User.objects.filter(username=username).exists():
                return JsonResponse({'error': 'Username already taken'}, status=400)

            # Create User
            user = User.objects.create_user(username=username, email=email)
            user.first_name = (name or '')[:30]
            user.save()

            # Create Profile
            Profile.objects.create(user=user, profile_pic=picture or '', credit_analysis=2)
            
            # Create Default Membership
            MemerShip.objects.create(user=user, membership_type='basic')

            refresh = RefreshToken.for_user(user)
            return JsonResponse({
                'status': 'success',
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': {
                    'username': user.username,
                    'email': user.email,
                    'membership_type': 'basic',
                    'membership_name': 'none',
                    'expiry_date': None,
                    'profile_pic': picture or '',
                    'total_analysis': 0,
                    'total_train': 0,
                    'credit_analysis': 0
                }
            })
    except ValidationError as ve:
        return JsonResponse({'error': f'Validation Error: {str(ve)}'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'Registration failed: {str(e)}'}, status=500)

from rest_framework.permissions import IsAuthenticated

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_username(request):
    new_username = request.data.get('username')
    if not new_username:
        return JsonResponse({'error': 'No username provided'}, status=400)
    
    if User.objects.filter(username=new_username).exclude(id=request.user.id).exists():
        return JsonResponse({'error': 'Username already taken'}, status=400)
        
    request.user.username = new_username
    request.user.save()
    return JsonResponse({'status': 'success', 'username': new_username})

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_profile(request):
    user = request.user
    
    # Ensure Profile exists
    profile, created = Profile.objects.get_or_create(user=user)
    
    # Generate a fresh access token so that JWT claims are synchronized with DB state
    refresh = RefreshToken.for_user(user)
    m_data = get_membership_status(user)
    
    return JsonResponse({
        'status': 'success',
        'access': str(refresh.access_token),
        'user': {
            'username': user.username,
            'email': user.email,
            'membership_type': m_data['membership_type'],
            'membership_name': m_data['membership_name'],
            'expiry_date': m_data['expiry_date'],
            'profile_pic': profile.profile_pic or '',
            'total_analysis': profile.total_analysis,
            'total_train': profile.total_train,
            'credit_analysis': profile.credit_analysis
        }
    })


