from django.urls import path

from . import views

urlpatterns = [
    path("", views.ContractListView.as_view(), name="home"),
    path("signup/", views.SignUpView.as_view(), name="signup"),
    path("contracts/new/", views.ContractCreateView.as_view(), name="contract-create"),
    path("contracts/<int:pk>/", views.ContractDetailView.as_view(), name="contract-detail"),
    path("contracts/<int:pk>/edit/", views.ContractUpdateView.as_view(), name="contract-update"),
    path("contracts/<int:pk>/delete/", views.ContractDeleteView.as_view(), name="contract-delete"),
    path("export/excel/", views.export_contracts_excel, name="export-excel"),
]
