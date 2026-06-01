from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
import json
import pandas as pd
import numpy as np
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from api.models import TrainedModel
from django.utils import timezone
from api.serializers import TrainedModelSerializer

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def is_auth_to_market_data(request):
    user = request.user
    from api.utils import get_membership_status
    m_data = get_membership_status(request.user)
    m_type = m_data['membership_type']
    
    limits = {'basic': 800, 'half': 2000, 'full': 5000}
    max_limit = limits.get(m_type, 800)

    return JsonResponse({'status': 'success', 'max_limit': max_limit})
    

class getTrainedModels(APIView):
    permission_classes = [AllowAny]
    def get(self, request):
        try:
            timeframe = request.query_params.get("timeframe")
            crypto_name = request.query_params.get("crypto_name")

            current_date = timezone.now()

            filters = {
                "expiry_date__gte": current_date
            }

            if timeframe:
                filters["timeframe"] = timeframe

            if crypto_name:
                filters["crypto_name"] = crypto_name

            models = TrainedModel.objects.filter(**filters).order_by("-date")
            data = TrainedModelSerializer(models, many=True).data
            return JsonResponse({'data': data})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
        
        