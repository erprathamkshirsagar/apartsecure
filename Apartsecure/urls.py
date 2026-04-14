from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenRefreshView

from .views import *
from django.urls import path
from . import views  

urlpatterns = [
    path("index/", views.Index, name="index"),

    path("signup/", SignupAPIView.as_view(), name="signup"),
    path("login/", LoginAPIView.as_view(), name="login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("logout/", LogoutAPIView.as_view(), name="logout"),
    path("builder-business/", BuilderBusinessAPIView.as_view(), name="builder-business"),
    path("blocks/<int:block_id>/sell/", SellBlockAPIView.as_view(), name="sell_block"),
    path("blocks/<int:block_id>/unsell/", UnsellBlockAPIView.as_view(), name="unsell_block"),
    path("dashboard/", DashboardAPIView.as_view(), name="dashboard"),
    path("security-manage/", SecurityManageAPIView.as_view(), name="security_manage"),
    path("societies/", SocietyListCreateAPIView.as_view(), name="society_list_create"),
    path("societies/<int:society_id>/", SocietyDetailAPIView.as_view(), name="society_detail"),
    path("notifications/", NotificationAPIView.as_view(), name="notifications"),
    path("societies/<int:society_id>/wings/", WingListCreateAPIView.as_view(), name="wing_list_create"),
    path("wings/<int:wing_id>/delete/", WingDeleteAPIView.as_view(), name="wing_delete"),
    path("societies/<int:society_id>/blocks/", BlockListCreateAPIView.as_view(), name="block_list_create"),
    path("blocks/<int:block_id>/delete/", BlockDeleteAPIView.as_view(), name="block_delete"),
    path("help-complaints/", HelpComplaintAPIView.as_view(), name="help_complaints"),
    path("emergency-contacts/", EmergencyContactAPIView.as_view(), name="emergency_contacts"),
    path("my-property/", MyPropertyAPIView.as_view()),
    path("family-members/", FamilyMemberListCreateAPIView.as_view(), name="family-members"),
path("family-members/<int:member_id>/", FamilyMemberDetailAPIView.as_view(), name="family-member-detail"),
path("resident-vehicles/", ResidentVehicleListCreateAPIView.as_view(), name="resident-vehicles"),
path("resident-vehicles/<int:vehicle_id>/", ResidentVehicleDetailAPIView.as_view(), name="resident-vehicle-detail"),
  path("security/assigned-societies/", AssignedSocietyListForSecurityAPIView.as_view(), name="assigned-societies-for-security"),
    path("societies/<int:society_id>/residents/", SocietyResidentsAPIView.as_view(), name="society-residents"),
    path("visitor-entry/", VisitorEntryAPIView.as_view(), name="visitor-entry"),
    path("visitor-logs/", VisitorLogsAPIView.as_view(), name="visitor-logs"),
    path("visitor-exit/<int:entry_id>/", VisitorExitAPIView.as_view(), name="visitor-exit"),
      path("staff-members/", ResidentStaffListCreateAPIView.as_view(), name="staff-members"),
    path("staff-members/<int:staff_id>/", ResidentStaffDetailAPIView.as_view(), name="staff-member-detail"),

    path("security/staff-search/", SecuritySearchStaffAPIView.as_view(), name="security-staff-search"),
    path("staff-entry/", StaffEntryAPIView.as_view(), name="staff-entry"),
    path("staff-exit/<int:attendance_id>/", StaffExitAPIView.as_view(), name="staff-exit"),

    path("staff-active/", StaffActiveInsideAPIView.as_view(), name="staff-active"),
    path("staff-attendance-history/", StaffAttendanceHistoryAPIView.as_view(), name="staff-attendance-history"),
    path("staff-monthly-summary/", StaffMonthlySummaryAPIView.as_view(), name="staff-monthly-summary"),
    path("entry-logs/", EntryLogsAPIView.as_view(), name="entry-logs"),
    path("security/self-attendance-status/", SecuritySelfAttendanceStatusAPIView.as_view(), name="security-self-attendance-status"),
path("security/self-entry/", SecuritySelfEntryAPIView.as_view(), name="security-self-entry"),
path("security/self-exit/", SecuritySelfExitAPIView.as_view(), name="security-self-exit"),
path("security/self-attendance-history/", SecuritySelfAttendanceHistoryAPIView.as_view(), name="security-self-attendance-history"),
path("resident-data/", ResidentDataAPIView.as_view(), name="resident-data"),
path("security-notifications/", SecurityNotificationListAPIView.as_view(), name="security-notifications"),
path("resident-notices/", ResidentNoticeListAPIView.as_view(), name="resident-notices"),
path("resident-complaints/", ResidentComplaintListCreateAPIView.as_view(), name="resident-complaints"),
path("builder-complaints/", BuilderComplaintListAPIView.as_view(), name="builder-complaints"),
path("builder-complaints/<int:complaint_id>/", BuilderComplaintUpdateAPIView.as_view(), name="builder-complaint-update"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)