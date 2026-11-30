from django.contrib import admin
from django.utils.html import format_html

from .models import Partner


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ('name', 'website', 'is_active', 'order', 'logo_preview')
    list_editable = ('is_active', 'order')
    list_filter = ('is_active',)
    search_fields = ('name', 'website', 'description')
    ordering = ('order', 'name')
    readonly_fields = ('logo_preview',)

    @admin.display(description='Логотип')
    def logo_preview(self, obj):
        if obj.logo:
            return format_html('<img src="{}" style="height:40px;" alt="{}">', obj.logo.url, obj.name)
        return '—'
