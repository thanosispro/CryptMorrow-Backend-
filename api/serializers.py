# create Serializers For TrainedModel
from .models import TrainedModel
from rest_framework import serializers

class TrainedModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrainedModel
        fields = '__all__'  