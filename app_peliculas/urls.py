from django.urls import path
from . import views

urlpatterns = [
    # Autenticación
    path('login/', views.iniciar_sesion, name='login'),
    path('logout/', views.cerrar_sesion, name='logout'),

    # Pantalla exclusiva para Clientes (Kiosco / Monitor de Cliente)
    path('cliente/', views.pantalla_cliente, name='pantalla_cliente'),
    path('cliente/estado-actual/', views.estado_caja_cliente, name='estado_caja_cliente'),

    # Catálogo e Inventario (Dashboard + CRUD)
    path('', views.lista_peliculas, name='lista_peliculas'),
    path('consultar/', views.consultar_pelicula, name='consultar_pelicula'),
    path('eliminar/<int:pelicula_id>/', views.eliminar_pelicula, name='eliminar_pelicula'),

    # Módulo de Caja: Rentas y Devoluciones (Cajero y Admin)
    path('caja/', views.panel_caja, name='panel_caja'),
    path('caja/actualizar-pantalla/', views.actualizar_pantalla_cliente, name='actualizar_pantalla_cliente'),
    path('caja/rentar/', views.procesar_renta, name='procesar_renta'),
    path('caja/devolver/<int:renta_id>/', views.devolver_renta, name='devolver_renta'),

    # Módulo de Administración de Usuarios y Permisos
    path('usuarios/', views.administrar_usuarios, name='administrar_usuarios'),
    path('usuarios/permisos/<int:user_id>/', views.actualizar_permisos, name='actualizar_permisos'),
    path('usuarios/eliminar/<int:user_id>/', views.eliminar_usuario, name='eliminar_usuario'),

    # Módulo de Respaldos de la Base de Datos
    path('respaldos/', views.panel_respaldos, name='panel_respaldos'),
    path('respaldos/crear/', views.crear_respaldo, name='crear_respaldo'),
    path('respaldos/restaurar/', views.restaurar_respaldo, name='restaurar_respaldo'),
]