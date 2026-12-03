"""Financial drill-down shells; amounts come from existing scoped APIs."""

from django.contrib.auth.views import redirect_to_login
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET

from apps.access.checks import require_capability, scope_for
from apps.portal.pages import _login_needed


@require_GET
@require_capability("view_costs")
def profitability(request, level="portfolio"):
    """Serve portfolio, account and project without changing source rules."""
    if _login_needed(request):
        return redirect_to_login(request.get_full_path())
    account = request.GET.get("nombre", "").strip()
    project = request.GET.get("id", "").strip()
    if level != "portfolio" and (
        not account or not scope_for(request).allows_account(account)
    ):
        raise Http404("No existe esa cuenta.")
    if level == "project" and (
        not project or not scope_for(request).allows_project(project, account)
    ):
        raise Http404("No existe ese proyecto.")
    return render(
        request,
        "pages/profitability.html",
        {
            "active": "operativa",
            "profitability_level": level,
            "account_name": account,
            "project_id": project,
            "current_year": timezone.localdate().year,
            "current_day": timezone.localdate().isoformat(),
        },
    )


@require_GET
def legacy_profitability(request, level="portfolio"):
    """Preserve old financial links under the Operations navigation."""
    names = {
        "portfolio": "portal:profitability",
        "account": "portal:profitability_account",
        "project": "portal:profitability_project",
    }
    url = reverse(names[level])
    query = request.GET.urlencode()
    return redirect(url + ("?" + query if query else ""))
