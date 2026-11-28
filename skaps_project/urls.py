from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('skaps.urls')),  # nukreipia į aplikacijos 'skaps' urls.py
    path('', include('pwa_webpush.urls')),
]
