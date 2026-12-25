from django.contrib import admin

from .models import Contract


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ("counterparty", "contract_type", "start_date", "end_date", "auto_renew", "owner")
    list_filter = ("contract_type", "auto_renew")
    search_fields = ("counterparty", "notes")
    date_hierarchy = "end_date"
