from django.urls import path

from . import views

app_name = 'catalogo'

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('nuestra-tienda/', views.nuestra_tienda, name='nuestra_tienda'),
    path('catalogo/', views.productos, name='productos'),
    path('catalogo/<slug:slug>/', views.detalle_producto, name='detalle_producto'),
]
