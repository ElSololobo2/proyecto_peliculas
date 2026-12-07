from django.contrib import admin
from .models import Pelicula, Renta

@admin.register(Pelicula)
class PeliculaAdmin(admin.ModelAdmin):
    list_display = ('id', 'titulo', 'genero', 'cantidad', 'estado', 'precio_renta')
    search_fields = ('titulo', 'genero')

@admin.register(Renta)
class RentaAdmin(admin.ModelAdmin):
    list_display = ('id', 'pelicula', 'cliente_nombre', 'cajero', 'total_pagado', 'estado', 'fecha_renta')
    list_filter = ('estado',)