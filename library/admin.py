from django.contrib import admin
from django.apps import apps

# Register all models in the library app
app = apps.get_app_config('library')
EXCLUDE_MODELS = {
    'useractivitylog', 'loginhistory', 'pinnednavitem', 'avatartheme',
    'notificationtemplate', 'webhookendpoint', 'pollvote', 'challengeprogress',
    'readingstreak', 'threadcomment', 'bookconditionaudit', 'eventwaitlist'
}

for model_name, model in app.models.items():
    if model_name.lower() in EXCLUDE_MODELS:
        continue
    try:
        class DynamicModelAdmin(admin.ModelAdmin):
            list_display = [f.name for f in model._meta.fields[:4]]
            search_fields = [f.name for f in model._meta.fields if f.__class__.__name__ in ('CharField', 'TextField')]
        
        admin.site.register(model, DynamicModelAdmin)
    except admin.sites.AlreadyRegistered:
        pass
