from django.contrib import admin
from .models import Profile
from .models import TrainedModel, PendingTrainingModel, MemerShip
# register profile model by displaying the proper fields
class ProfileAdmin(admin.ModelAdmin):
    # Dynamically get all field names
    list_display = ['user', 'profile_pic', 'total_analysis', 'total_train']
    search_fields = ['user__username', 'user__email']
    ordering = ['-user__date_joined']
    
# register all the models 
admin.site.register(Profile, ProfileAdmin)
admin.site.register(TrainedModel)
admin.site.register(PendingTrainingModel)
admin.site.register(MemerShip)


