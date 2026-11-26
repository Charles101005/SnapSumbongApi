from django.urls import path

from .views.report_view import ReportImageSignatureView, ReportListView, ReportDetailView, ReportConfirmResolutionView, ReportReopenView, ReportTransferView, ReportClaimView, report_history_detail_view
from .views.hazard_category_view import HazardCategoryListView
from .views.lookup_view import lookup_report_view


urlpatterns = [
    path('image-signature/', ReportImageSignatureView.as_view(), name='report_image_signature'),

    path('hazard-category/', HazardCategoryListView.as_view(), name='hazard_category_list'),

    path('lookup/', lookup_report_view, name='lookup_report'),

    path('history/<str:report_number>/', report_history_detail_view, name='report_history'),
    path('<str:report_number>/confirm-resolution/', ReportConfirmResolutionView.as_view(), name='report_confirm_resolution'),
    path('<str:report_number>/reopen/', ReportReopenView.as_view(), name='report_reopen'),
    path('<str:report_number>/transfer/', ReportTransferView.as_view(), name='report_transfer'),
    path('<str:report_number>/claim/', ReportClaimView.as_view(), name='report_claim'),
    path('', ReportListView.as_view(), name='report_list'),
    path('<str:report_number>/', ReportDetailView.as_view(), name='report_detail'),

]
