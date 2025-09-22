from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DestinationViewSet
from . import views

# Set up API router
router = DefaultRouter()
router.register(r'destinations', DestinationViewSet, basename='destination')

urlpatterns = [

    path('api/', include(router.urls)),

    path('', views.destination_list, name='destination_list'),
    path('create/', views.create_destination, name='create_destination'),
    path('update/<int:id>/', views.update_destination, name='update_destination'),
    path('delete/<int:id>/', views.delete_destination, name='delete_destination'),
    path('destination/<int:id>/', views.destination_detail, name='destination_detail'),
    path('search/', views.search_destination, name='search_destination'),
]

