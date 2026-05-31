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
def get_market_data(request):
    coin = request.data.get('coin', 'BTC').upper()
    limit = int(request.data.get('limit', 100))
    timeframe = request.data.get('timeframe', 'histoday') 
    
    from api.utils import get_membership_status
    m_data = get_membership_status(request.user)
    m_type = m_data['membership_type']
    
    limits = {'basic': 800, 'half': 2000, 'full': 5000}
    max_limit = limits.get(m_type, 800)
    
    if limit > max_limit:
        return JsonResponse({'error': f'Limit exceeded for {m_type}. Max allowed is {max_limit}.'}, status=403)

    from tvDatafeed import TvDatafeed, Interval
    
    # Map timeframes to tvDatafeed Interval constants
    tf_map = {
        'histominute': Interval.in_1_minute,
        'histohour': Interval.in_1_hour,
        '1h': Interval.in_1_hour,
        '2h': Interval.in_2_hour,
        '3h': Interval.in_3_hour,
        '4h': Interval.in_4_hour,
        'histoday': Interval.in_daily,
        'daily': Interval.in_daily,
        'weekly': Interval.in_weekly
    }
    
    tv_interval = tf_map.get(timeframe, Interval.in_daily)
    tv = TvDatafeed()
    symbol = f"{coin}USDT"
    
    # We fetch extra to ensure indicators (RSI/MACD) have enough lead-in data
    fetch_limit = limit + 50
    
    try:
        # Fetch data using tvDatafeed
        df = tv.get_hist(
            symbol=symbol,
            exchange='BINANCE',
            interval=tv_interval,
            n_bars=fetch_limit
        )
        
        if df is None or df.empty:
            return JsonResponse({'error': f'No data received for {symbol} on BINANCE.'}, status=404)

        # Convert index (datetime) to 'time' column in seconds
        df['time'] = df.index.view('int64') // 10**9
        
        # Ensure column names are lowercase as expected by indicator logic
        df.columns = [col.lower() for col in df.columns]

        # --- Data Processing ---
        # 1. Indicators (RSI, MACD, BB)
        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        df['rsi'] = 100 - (100 / (1 + (gain / loss)))

        # MACD
        exp1 = df['close'].ewm(span=12, adjust=False).mean()
        exp2 = df['close'].ewm(span=26, adjust=False).mean()
        df['macd'] = exp1 - exp2
        df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()

        # Bollinger Bands
        df['bb_middle'] = df['close'].rolling(window=20).mean()
        std = df['close'].rolling(window=20).std()
        df['bb_upper'] = df['bb_middle'] + (std * 2)
        df['bb_lower'] = df['bb_middle'] - (std * 2)

        # 2. Pattern Recognition (Full Membership)
        if m_type == 'full':
            body = abs(df['close'] - df['open'])
            range_total = df['high'] - df['low']
            # Doji
            df['pattern_doji'] = body <= (range_total * 0.1)
            # Hammer
            lower_wick = df[['open', 'close']].min(axis=1) - df['low']
            upper_wick = df['high'] - df[['open', 'close']].max(axis=1)
            df['pattern_hammer'] = (lower_wick > (body * 2)) & (upper_wick < body)

        # 3. Clean and Slice
        df = df.tail(limit) # Slice to exactly what user requested
        
        # Replace 0 or NaN with None (JSON null) and drop rows where indicators failed
        df = df.replace({np.nan: None, 0: None}).dropna(subset=['rsi'])
        
        return JsonResponse({
            'status': 'success',
            'coin': coin,
            'membership': m_type,
            'count': len(df),
            'data': df.to_dict('records')
        })

    except Exception as e:
        return JsonResponse({'error': f'tvDatafeed Error: {str(e)}'}, status=500)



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
        
        