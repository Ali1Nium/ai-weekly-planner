"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
# config/urls.py
from ninja_extra import NinjaExtraAPI
from apps.auth_app.api import router as auth_router
from apps.planner.api import router as planner_router
from django.urls import path
from django.contrib import admin

api = NinjaExtraAPI(title="Weekly Planner API", version="1.0.0")
api.add_router("/auth", auth_router)
api.add_router("/planner", planner_router)

urlpatterns = [
    path('admin/', admin.site.urls),
    path("api/", api.urls),
] 