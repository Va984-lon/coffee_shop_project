from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from core import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('', views.pos_view, name='pos_view'),
    path('api/create_order/', views.create_order, name='create_order'),
    path('api/register_customer/', views.register_customer, name='register_customer'),
    path('api/lookup_customer/', views.lookup_customer, name='lookup_customer'),
    path('api/send_bonus_email/', views.send_bonus_email, name='send_bonus_email'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)