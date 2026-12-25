from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.mixins import UserPassesTestMixin
from django.db.models import Case, IntegerField, Q, Value, When
from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .forms import ContractForm, SignUpForm
from .models import Contract


def _apply_filters(request):
    """Return the owner's contracts filtered by the GET parameters."""
    qs = Contract.objects.filter(owner=request.user)
    query = request.GET.get("q", "").strip()
    if query:
        qs = qs.filter(Q(counterparty__icontains=query) | Q(notes__icontains=query))

    status = request.GET.get("status", "")
    lookups = Contract.status_filter(status)
    if lookups:
        qs = qs.filter(**lookups)

    date_from = request.GET.get("date_from", "").strip()
    if date_from:
        qs = qs.filter(end_date__gte=date_from)
    date_to = request.GET.get("date_to", "").strip()
    if date_to:
        qs = qs.filter(end_date__lte=date_to)
    return qs


class ContractListView(LoginRequiredMixin, ListView):
    """Dashboard: counters, 7-day alert, filters and the contract table."""

    model = Contract
    template_name = "contracts/home.html"
    context_object_name = "contracts"

    def get_queryset(self):
        qs = _apply_filters(self.request)
        today = timezone.localdate()
        return qs.annotate(
            is_expired_flag=Case(
                When(end_date__lt=today, then=Value(1)),
                default=Value(0),
                output_field=IntegerField(),
            )
        ).order_by("is_expired_flag", "end_date")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        mine = Contract.objects.filter(owner=self.request.user)
        context.update(
            {
                "today": today,
                "total_count": mine.count(),
                "active_count": mine.filter(**Contract.status_filter("active", today)).count(),
                "expiring_count": mine.filter(**Contract.status_filter("expiring", today)).count(),
                "expired_count": mine.filter(**Contract.status_filter("expired", today)).count(),
                "critical_contracts": mine.filter(
                    end_date__gte=today,
                    end_date__lte=today + timedelta(days=Contract.CRITICAL_DAYS),
                ).order_by("end_date"),
                "filters": {
                    "q": self.request.GET.get("q", ""),
                    "status": self.request.GET.get("status", ""),
                    "date_from": self.request.GET.get("date_from", ""),
                    "date_to": self.request.GET.get("date_to", ""),
                },
                "has_filters": any(self.request.GET.get(key) for key in ("q", "status", "date_from", "date_to")),
            }
        )
        return context


class ContractDetailView(LoginRequiredMixin, DetailView):
    model = Contract
    template_name = "contracts/contract_detail.html"

    def get_queryset(self):
        return Contract.objects.filter(owner=self.request.user)


class OwnerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Only the owner of a contract may edit or delete it."""

    model = Contract

    def test_func(self):
        return self.get_object().owner == self.request.user


class ContractCreateView(LoginRequiredMixin, CreateView):
    model = Contract
    form_class = ContractForm
    template_name = "contracts/contract_form.html"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, "تم إضافة العقد بنجاح.")
        return super().form_valid(form)


class ContractUpdateView(OwnerRequiredMixin, UpdateView):
    model = Contract
    form_class = ContractForm
    template_name = "contracts/contract_form.html"

    def form_valid(self, form):
        messages.success(self.request, "تم تحديث العقد بنجاح.")
        return super().form_valid(form)


class ContractDeleteView(OwnerRequiredMixin, DeleteView):
    model = Contract
    template_name = "contracts/contract_confirm_delete.html"
    success_url = reverse_lazy("home")

    def form_valid(self, form):
        messages.success(self.request, "تم حذف العقد.")
        return super().form_valid(form)


class SignUpView(CreateView):
    """Invite-only registration; closed entirely when no invite code is set."""

    form_class = SignUpForm
    template_name = "contracts/signup.html"
    success_url = reverse_lazy("home")

    def dispatch(self, request, *args, **kwargs):
        if not getattr(settings, "SIGNUP_INVITE_CODE", ""):
            messages.info(request, "التسجيل مقفول على النسخة التجريبية. استخدم حساب demo.")
            return redirect("login")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        from django.contrib.auth import login

        login(self.request, self.object)
        messages.success(self.request, "تم إنشاء الحساب وتسجيل الدخول.")
        return response


def export_contracts_excel(request):
    """Download the (filtered) contract list as an .xlsx workbook."""
    if not request.user.is_authenticated:
        from django.contrib.auth.views import redirect_to_login

        return redirect_to_login(request.get_full_path())

    contracts = _apply_filters(request).order_by("end_date")

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "العقود"
    sheet.sheet_view.rightToLeft = True

    headers = [
        "الطرف الثاني",
        "نوع العقد",
        "تاريخ البداية",
        "تاريخ الانتهاء",
        "الأيام المتبقية",
        "الحالة",
        "تجديد تلقائي",
        "ملاحظات",
    ]
    header_font = Font(bold=True, color="FFFFFF", size=12)
    header_fill = PatternFill("solid", fgColor="0D6EFD")
    thin = Side(style="thin", color="DEE2E6")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    sheet.append(headers)
    for cell in sheet[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border

    for contract in contracts:
        sheet.append(
            [
                contract.counterparty,
                contract.get_contract_type_display(),
                contract.start_date.strftime("%Y-%m-%d"),
                contract.end_date.strftime("%Y-%m-%d"),
                contract.days_left,
                contract.status_label,
                "نعم" if contract.auto_renew else "لا",
                contract.notes,
            ]
        )

    for row in sheet.iter_rows(min_row=2, max_row=sheet.max_row):
        for cell in row:
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border

    widths = [28, 14, 14, 14, 14, 18, 12, 40]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    filename = "contracts-{}.xlsx".format(timezone.localdate().isoformat())
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    workbook.save(response)
    return response
