from django.contrib import admin
from .models import Service, Category, Floor, Room, Equipment, Report


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ['name', 'email']
    search_fields = ['name', 'email']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'service']
    list_filter = ['service']


class RoomInline(admin.TabularInline):
    model = Room
    extra = 0


@admin.register(Floor)
class FloorAdmin(admin.ModelAdmin):
    list_display = ['name', 'order']
    inlines = [RoomInline]


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['name', 'floor', 'pos_x', 'pos_y', 'width', 'height']
    list_filter = ['floor']
    search_fields = ['name']


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'room', 'category', 'open_reports_count', 'created_at']
    list_filter = ['category', 'room__floor']
    search_fields = ['code', 'name', 'room__name']


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ['equipment', 'status', 'created_at', 'resolved_at']
    list_filter = ['status', 'equipment__category']
    search_fields = ['equipment__code', 'equipment__name', 'description']
    actions = ['mark_as_resolved']

    @admin.action(description='Označi izbrane prijave kot rešene')
    def mark_as_resolved(self, request, queryset):
        for report in queryset:
            report.mark_resolved()
