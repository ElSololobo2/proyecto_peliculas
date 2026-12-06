from django.urls import path
from . import views

urlpatterns = [
    # Autenticación
    path('login/', views.iniciar_sesion, name='login'),
    path('logout/', views.cerrar_sesion, name='logout'),

    # Catálogo y CRUD de películas
    path('', views.lista_peliculas, name='lista_peliculas'),
    path('consultar/', views.consultar_pelicula, name='consultar_pelicula'),
    path('eliminar/<int:pelicula_id>/', views.eliminar_pelicula, name='eliminar_pelicula'),

    # Módulo de administración de usuarios y permisos (Punto 4)
    path('usuarios/', views.administrar_usuarios, name='administrar_usuarios'),
    path('usuarios/permisos/<int:user_id>/', views.actualizar_permisos, name='actualizar_permisos'),
    path('usuarios/eliminar/<int:user_id>/', views.eliminar_usuario, name='eliminar_usuario'),
]