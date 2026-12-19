"""Root URL configuration for the Blog project."""

from django.contrib import admin
from django.urls import include, path

from blogs import views as blog_views

handler403 = 'blogs.views.permission_denied'

urlpatterns = [
    path('admin/', admin.site.urls),
    # Register before including auth URLs so /accounts/register/ is ours.
    path('accounts/register/', blog_views.register, name='register'),
    path('accounts/', include('django.contrib.auth.urls')),
    path('', include('blogs.urls')),
]
