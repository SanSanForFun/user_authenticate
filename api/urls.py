from django.urls import path
from users import views as user_views
from permissions import views as perm_views
from api import views as api_views

urlpatterns = [
    # Auth
    path('auth/register/', user_views.register),
    path('auth/login/', user_views.login_view),
    path('auth/logout/', user_views.logout_view),
    path('users/update/', user_views.update_profile),
    path('users/delete/', user_views.delete_account),

    # Permissions (admin only)
    path('permissions/rules/', perm_views.manage_rules),
    path('permissions/rules/<int:rule_id>/', perm_views.delete_rule),

    # Mock API
    path('mock/projects/', api_views.get_projects),
    path('mock/projects/create/', api_views.create_project),
    path('mock/projects/<int:project_id>/delete/', api_views.delete_project),
]