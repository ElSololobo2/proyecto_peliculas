from django.db import models
from django.core.validators import MinValueValidator
from django.contrib.auth.models import User
from django.utils import timezone


class Pelicula(models.Model):
    ESTADO_CHOICES = [
        ('Disponible', 'Disponible'),
        ('Pocas unidades', 'Pocas unidades'),
        ('Agotado', 'Agotado'),
    ]

    titulo = models.CharField(max_length=200)
    genero = models.CharField(max_length=100)
    comentarios = models.TextField(blank=True, null=True)
    proveedor = models.IntegerField(
        validators=[MinValueValidator(0)],
        default=0,
        help_text="ID del proveedor"
    )
    cantidad = models.IntegerField(
        validators=[MinValueValidator(0)],
        default=0
    )
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default='Disponible'
    )
    precio_renta = models.IntegerField(
        validators=[MinValueValidator(0)],
        default=0
    )

    def actualizar_estado_automatico(self):
        if self.cantidad <= 0:
            self.cantidad = 0
            self.estado = 'Agotado'
        elif self.cantidad <= 3:
            self.estado = 'Pocas unidades'
        else:
            self.estado = 'Disponible'

    def save(self, *args, **kwargs):
        self.actualizar_estado_automatico()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.titulo


class Renta(models.Model):
    ESTADO_RENTA = [
        ('Activa', 'Activa (En curso)'),
        ('Devuelta', 'Devuelta'),
    ]

    pelicula = models.ForeignKey(Pelicula, on_delete=models.PROTECT, related_name='rentas')
    cajero = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='rentas_atendidas')
    cliente_nombre = models.CharField(max_length=150)
    cliente_telefono = models.CharField(max_length=30, blank=True, null=True)
    cantidad = models.IntegerField(validators=[MinValueValidator(1)], default=1)
    dias_renta = models.IntegerField(validators=[MinValueValidator(1)], default=1)
    total_pagado = models.IntegerField(validators=[MinValueValidator(0)], default=0)
    fecha_renta = models.DateTimeField(default=timezone.now)
    fecha_devolucion_estimada = models.DateTimeField()
    fecha_devolucion_real = models.DateTimeField(blank=True, null=True)
    estado = models.CharField(max_length=20, choices=ESTADO_RENTA, default='Activa')

    def __str__(self):
        return f"Renta #{self.id} - {self.pelicula.titulo} ({self.cliente_nombre})"