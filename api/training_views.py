from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from django.http import JsonResponse
from .models import TrainedModel, PendingTrainingModel
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from gradio_client import Client
SECRET_CODE = "ilovemypythonprogram"

@api_view(['POST'])
@permission_classes([AllowAny])
def insert_trained_model(request):
    # Secret validation from parameter (can be in data or query params)
    secret = request.data.get('secret') or request.query_params.get('secret')
    
    if secret != SECRET_CODE:
        return JsonResponse({'error': 'Matrix Access Denied: Incorrect Secret Key.'}, status=403)

    try:
        crypto_name = request.data.get('crypto_name')
        timeframe = request.data.get('timeframe')
        tsym = request.data.get('tsym', 'USD')
        results = request.data.get('results') 
        pendingId = request.data.get("pendingId")
        expiry_date = request.data.get('expiry_date')

        if not all([crypto_name, timeframe, results]):
            return JsonResponse({'error': 'Missing required training parameters.'}, status=400)

        trained = TrainedModel.objects.create(
            crypto_name=crypto_name,
            timeframe=timeframe,
            tsym=tsym,
            results=results,
            expiry_date=expiry_date
        )
        if pendingId:
            PendingTrainingModel.objects.filter(id=pendingId).delete()
        return JsonResponse({
            'status': 'success',
            'message': 'Trained model node successfully integrated.',
            'id': trained.id
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


import datetime
import requests
import threading



@api_view(['POST'])
@permission_classes([AllowAny])
def response_for_huggingface(request):
    sec_code = request.data.get('secret')
    if sec_code != SECRET_CODE:
        return JsonResponse({'error': 'Matrix Access Denied: Incorrect Secret Key.'}, status=403)
    
    timeFrame = request.data.get('timeframe')
    crypto_name = request.data.get('crypto_name')
    # Handle the 'tysm' typo and default to 'USD'
    tsym = request.data.get('tsym') or request.data.get('tysm') or 'USD'
    
    # Use timezone-aware now
    current_date = timezone.now()
    
    pendingObj = PendingTrainingModel.objects.filter(
        crypto_name=crypto_name,
        timeframe=timeFrame,
        tsym=tsym,
        expiry_date__gte=current_date
    ).order_by('-date').first()
    
    
    if not pendingObj:
        # One last check without tsym filter just in case of weirdness, or just return 404
        return JsonResponse({'error': 'No pending training found.'}, status=404)
    
    # return the Pending ID for hugging face
    return JsonResponse({
        'id': pendingObj.id,
        'crypto_name': pendingObj.crypto_name,
        'timeframe': pendingObj.timeframe,
        'tsym': pendingObj.tsym,
        'expiry_date': pendingObj.expiry_date
    })
    
    
    

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_prediction(request):
    user = request.user
    if user.profile.credit_analysis == 0:
        return JsonResponse({'error': 'Opps! You have no credits left. Please purchase a plan to continue.  Or Wait Till Next Day '}, status=403)
    
    crypto_name = request.query_params.get('crypto_name')
    timeframe = request.query_params.get('timeframe')
    tsym = request.query_params.get('tsym', 'USD')
    print(crypto_name,timeframe,tsym)
    if not all([crypto_name, timeframe]):
        return JsonResponse({'error': 'Matrix parameters missing.'}, status=400)
    
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    user.profile.credit_analysis -= 1
    user.profile.save()
    print(crypto_name,timeframe,tsym,now_utc)

    try:
        user.profile.total_analysis += 1
        user.profile.save()
        
        # 1. Check if model already exists
        prediction = TrainedModel.objects.filter(
            crypto_name=crypto_name, 
            timeframe=timeframe,
            tsym=tsym,
            expiry_date__gte=now_utc
        ).order_by('-date').first()
        
        if prediction:
            return JsonResponse({
                'status': 'success',
                'crypto_name': crypto_name,
                'timeframe': timeframe,
                'timeframe': timeframe,
                'tsym': tsym,
                'date': prediction.expiry_date,
                'results': prediction.results,
            })
            
        # 2. Check if it's already pending 
        is_pending = PendingTrainingModel.objects.filter(
            crypto_name=crypto_name,
            timeframe=timeframe,
            tsym=tsym,
            expiry_date__gte=now_utc
        ).exists()
        
        if is_pending:
            return JsonResponse({
                'status': 'pending',
                'message': 'Model is getting trained already, please wait for few minutes (5-10 minutes).'
            })
        user.profile.total_train += 1
        user.profile.save()
        # 3. Create Pending entry and Trigger Instant Training
        expiry_calc = now_utc + datetime.timedelta(hours=1)
        if "d" in timeframe:
            expiry_calc = now_utc + datetime.timedelta(days=1)

        PendingTrainingModel.objects.create(
            crypto_name=crypto_name,
            timeframe=timeframe,
            tsym=tsym,
            expiry_date=expiry_calc
        )

        def trigger_hf(c_name, t_frame, target_sym):
            try:
                client = Client("freegpu/CryptTraining")
                result = client.predict(
                    target_sym,
                    c_name,
                    t_frame,
                    api_name="/run_prediction_for_gradio",
                )
            except Exception as e:
                print(f"HF Thread Error: {e}")

        threading.Thread(
            target=trigger_hf, 
            args=(crypto_name, timeframe, tsym),
            daemon=True
        ).start()

        return JsonResponse({
            'status': 'started',
            'message': 'No trained model found for your criteria. Instant training has been queued and started. Please check back in 5-10 minutes.'
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


