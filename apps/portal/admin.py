"""Explicit consolidation settings and read-only financial review audit."""

from django.contrib import admin

from apps.portal.models import (
    FinancialAccountGroup,
    FinancialAccountMember,
    FinancialReview,
)


class FinancialMemberInline(admin.TabularInline):
    """Maintain explicit membership without name-prefix business rules."""

    model = FinancialAccountMember
    extra = 0


@admin.register(FinancialAccountGroup)
class FinancialGroupAdmin(admin.ModelAdmin):
    """Group configuration is administrative, not inferred from new sales."""

    inlines = [FinancialMemberInline]
    search_fields = ["name"]


@admin.register(FinancialReview)
class FinancialReviewAdmin(admin.ModelAdmin):
    """An audit entry can only be superseded by a new authorized review."""

    list_display = ["account", "project", "status", "actor", "recorded_at"]
    search_fields = ["account", "project", "opportunity"]

    def has_add_permission(self, request):
        """New reviews go through the scoped review API."""
        return False

    def has_change_permission(self, request, obj=None):
        """Audit history cannot be overwritten."""
        return False

    def has_delete_permission(self, request, obj=None):
        """Audit history cannot be deleted through admin."""
        return False
