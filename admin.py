from django.contrib import admin

# Register your models here.
from .models import  ToolResource, Feedback, UserProfile, CaseStudy

@admin.register(CaseStudy)
class CaseStudyAdmin(admin.ModelAdmin):
    list_display = ['title', 'uploaded_by', 'uploaded_at', 'is_approved']
    list_filter = ['is_approved', 'uploaded_at']
    search_fields = ['title', 'description', 'uploaded_by__username']
    actions = ['approve_case_studies']
    
    def approve_case_studies(self, request, queryset):
        updated = queryset.update(is_approved=True)
        self.message_user(request, f'{updated} case studies were approved.')
    approve_case_studies.short_description = "Approve selected case studies"

admin.site.register(ToolResource)
admin.site.register(Feedback)
admin.site.register(UserProfile)
admin.site.site_header = "CyberIRHub Admin"
admin.site.site_title = "CyberIRHub Admin Portal"
