import json
import os
import shutil
import subprocess
from datetime import datetime, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import Group, Permission, User
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Pelicula, Renta

# Estado en vivo compartido entre Caja y Pantalla de Cliente
TICKET_EN_VIVO = {
    'activo': False,
    'items': [],
    'cliente_nombre': '',
    'subtotal': 0,
    'total': 0,
    'ultima_actualizacion': '',
}


def _obtener_grupo_cliente():
    grupo, _ = Group.objects.get_or_create(name='Pantalla_Cliente')
    return grupo


def es_cliente(user):
    if not user.is_authenticated or user.is_superuser or user.is_staff:
        return False
    # Es cliente si pertenece al grupo Pantalla_Cliente, se llama 'cliente' o no tiene ningún permiso de Pelicula
    if user.groups.filter(name='Pantalla_Cliente').exists() or user.username.lower() == 'cliente':
        return True
    tiene_permisos_pelicula = (
        user.has_perm('app_peliculas.view_pelicula') or
        user.has_perm('app_peliculas.add_pelicula') or
        user.has_perm('app_peliculas.change_pelicula') or
        user.has_perm('app_peliculas.delete_pelicula')
    )
    return not tiene_permisos_pelicula


# ==========================================================================
# 0. AUTENTICACIÓN (LOGIN / LOGOUT)
# ==========================================================================

def iniciar_sesion(request):
    if request.user.is_authenticated:
        if es_cliente(request.user):
            return redirect('pantalla_cliente')
        return redirect('lista_peliculas')

    if request.method == 'POST':
        usuario = request.POST.get('username')
        contrasena = request.POST.get('password')
        user = authenticate(request, username=usuario, password=contrasena)

        if user is not None:
            login(request, user)
            if es_cliente(user):
                return redirect('pantalla_cliente')
            return redirect('lista_peliculas')
        else:
            messages.error(request, 'Usuario o contraseña incorrectos.')

    return render(request, 'app_peliculas/login.html')


def cerrar_sesion(request):
    logout(request)
    return redirect('login')


# ==========================================================================
# 0.5 PANTALLA EXCLUSIVA DE CLIENTE (SOLO LECTURA Y SEGUIMIENTO EN VIVO)
# ==========================================================================

@login_required
def pantalla_cliente(request):
    peliculas_catalogo = Pelicula.objects.all().order_by('titulo')
    return render(
        request,
        'app_peliculas/pantalla_cliente.html',
        {
            'peliculas': peliculas_catalogo,
            'solo_cliente': es_cliente(request.user),
        }
    )


@login_required
def estado_caja_cliente(request):
    return JsonResponse(TICKET_EN_VIVO)


@login_required
@require_POST
def actualizar_pantalla_cliente(request):
    if es_cliente(request.user):
        return JsonResponse({'ok': False}, status=403)

    try:
        data = json.loads(request.body.decode('utf-8'))
        TICKET_EN_VIVO['activo'] = bool(data.get('activo', False))
        TICKET_EN_VIVO['items'] = data.get('items', [])
        TICKET_EN_VIVO['cliente_nombre'] = data.get('cliente_nombre', '')
        TICKET_EN_VIVO['subtotal'] = int(data.get('subtotal', 0))
        TICKET_EN_VIVO['total'] = int(data.get('total', 0))
        TICKET_EN_VIVO['ultima_actualizacion'] = timezone.now().strftime('%H:%M:%S')
        return JsonResponse({'ok': True})
    except Exception as e:
        return JsonResponse({'ok': False, 'error': str(e)}, status=400)


# ==========================================================================
# 1. CATÁLOGO, INVENTARIO Y DASHBOARD (SOLO ADMIN Y CAJERO)
# ==========================================================================

@login_required
def lista_peliculas(request):
    if es_cliente(request.user):
        return redirect('pantalla_cliente')

    if request.method == 'POST':
        pelicula_id = request.POST.get('pelicula_id')
        titulo = request.POST.get('titulo')
        genero = request.POST.get('genero')
        comentarios = request.POST.get('comentarios')
        proveedor = request.POST.get('proveedor') or 0
        cantidad = request.POST.get('cantidad') or 0
        precio_renta = request.POST.get('precio_renta') or 0

        if titulo:
            if pelicula_id:
                if not request.user.has_perm('app_peliculas.change_pelicula'):
                    messages.error(request, 'No tienes permiso para modificar películas.')
                    return redirect('lista_peliculas')

                pelicula = get_object_or_404(Pelicula, id=pelicula_id)
                pelicula.titulo = titulo
                pelicula.genero = genero
                pelicula.comentarios = comentarios
                pelicula.proveedor = int(proveedor)
                pelicula.cantidad = int(cantidad)
                pelicula.precio_renta = int(precio_renta)
                pelicula.save()
                messages.success(request, f'Película "{pelicula.titulo}" actualizada correctamente.')
            else:
                if not request.user.has_perm('app_peliculas.add_pelicula'):
                    messages.error(request, 'No tienes permiso para agregar películas.')
                    return redirect('lista_peliculas')

                nueva = Pelicula.objects.create(
                    titulo=titulo,
                    genero=genero,
                    comentarios=comentarios,
                    proveedor=int(proveedor),
                    cantidad=int(cantidad),
                    precio_renta=int(precio_renta),
                )
                messages.success(request, f'Película "{nueva.titulo}" registrada en el catálogo.')

        return redirect('lista_peliculas')

    puede_ver = request.user.has_perm('app_peliculas.view_pelicula')
    peliculas = Pelicula.objects.all().order_by('-id') if puede_ver else []

    total_titulos = Pelicula.objects.count()
    copias_disponibles = Pelicula.objects.aggregate(total=Sum('cantidad'))['total'] or 0
    rentas_activas = Renta.objects.filter(estado='Activa').count()
    ingresos_totales = Renta.objects.aggregate(total=Sum('total_pagado'))['total'] or 0

    return render(
        request,
        'app_peliculas/lista_peliculas.html',
        {
            'peliculas': peliculas,
            'puede_ver': puede_ver,
            'total_titulos': total_titulos,
            'copias_disponibles': copias_disponibles,
            'rentas_activas': rentas_activas,
            'ingresos_totales': ingresos_totales,
        }
    )


@login_required
def consultar_pelicula(request):
    if es_cliente(request.user) or not request.user.has_perm('app_peliculas.view_pelicula'):
        return JsonResponse({
            'encontrada': False,
            'mensaje': 'No tienes permiso para consultar detalles internos.',
        })

    id_pelicula = request.GET.get('id')
    try:
        pelicula = Pelicula.objects.get(id=id_pelicula)
        return JsonResponse({
            'encontrada': True,
            'id': pelicula.id,
            'titulo': pelicula.titulo,
            'genero': pelicula.genero,
            'comentarios': pelicula.comentarios,
            'proveedor': pelicula.proveedor,
            'cantidad': pelicula.cantidad,
            'estado': pelicula.estado,
            'precio_renta': pelicula.precio_renta,
        })
    except (Pelicula.DoesNotExist, ValueError, TypeError):
        return JsonResponse({
            'encontrada': False,
            'mensaje': 'No se encontró ninguna película con ese ID.',
        })


@login_required
@require_POST
def eliminar_pelicula(request, pelicula_id):
    if es_cliente(request.user) or not request.user.has_perm('app_peliculas.delete_pelicula'):
        messages.error(request, 'No tienes permiso para eliminar películas.')
        return redirect('lista_peliculas')

    try:
        with transaction.atomic():
            pelicula = get_object_or_404(Pelicula, id=pelicula_id)
            titulo = pelicula.titulo
            pelicula.delete()
        messages.success(request, f'Película "{titulo}" eliminada del inventario.')
    except Exception as e:
        messages.error(request, f'No se puede eliminar la película porque tiene rentas asociadas: {e}')

    return redirect('lista_peliculas')


# ==========================================================================
# 2. MÓDULO DE CAJA: RENTAS Y DEVOLUCIONES (PROHIBIDO PARA CLIENTE)
# ==========================================================================

@login_required
def panel_caja(request):
    if es_cliente(request.user):
        return redirect('pantalla_cliente')

    if not request.user.has_perm('app_peliculas.view_pelicula'):
        messages.error(request, 'No tienes permisos suficientes para operar la caja.')
        return redirect('lista_peliculas')

    peliculas_disponibles = Pelicula.objects.filter(cantidad__gt=0).order_by('titulo')
    rentas_activas = Renta.objects.select_related('pelicula', 'cajero').filter(estado='Activa').order_by('-fecha_renta')
    historial_devueltas = Renta.objects.select_related('pelicula', 'cajero').filter(estado='Devuelta').order_by('-fecha_devolucion_real')[:15]

    return render(
        request,
        'app_peliculas/caja.html',
        {
            'peliculas_disponibles': peliculas_disponibles,
            'rentas_activas': rentas_activas,
            'historial_devueltas': historial_devueltas,
            'ahora': timezone.now(),
        }
    )


@login_required
@require_POST
def procesar_renta(request):
    if es_cliente(request.user) or not request.user.has_perm('app_peliculas.view_pelicula'):
        return redirect('pantalla_cliente')

    carrito_json = request.POST.get('carrito_json', '').strip()
    cliente_nombre = request.POST.get('cliente_nombre', '').strip()
    cliente_telefono = request.POST.get('cliente_telefono', '').strip()

    if not cliente_nombre:
        messages.error(request, 'Ingresa el nombre del cliente antes de cobrar.')
        return redirect('panel_caja')

    try:
        items = json.loads(carrito_json) if carrito_json else []
    except json.JSONDecodeError:
        items = []

    if not items:
        messages.error(request, 'Agrega al menos una película al ticket antes de cobrar.')
        return redirect('panel_caja')

    try:
        total_general = 0
        with transaction.atomic():
            for item in items:
                pelicula = Pelicula.objects.select_for_update().get(id=int(item['id']))
                cantidad = int(item['cantidad'])
                dias_renta = int(item['dias'])

                if pelicula.cantidad < cantidad:
                    raise ValueError(f'Stock insuficiente para "{pelicula.titulo}". Disponibles: {pelicula.cantidad}.')

                subtotal = pelicula.precio_renta * cantidad * dias_renta
                total_general += subtotal
                fecha_entrega = timezone.now() + timedelta(days=dias_renta)

                Renta.objects.create(
                    pelicula=pelicula,
                    cajero=request.user,
                    cliente_nombre=cliente_nombre,
                    cliente_telefono=cliente_telefono,
                    cantidad=cantidad,
                    dias_renta=dias_renta,
                    total_pagado=subtotal,
                    fecha_devolucion_estimada=fecha_entrega,
                    estado='Activa'
                )

                pelicula.cantidad -= cantidad
                pelicula.save()

        TICKET_EN_VIVO['activo'] = False
        TICKET_EN_VIVO['items'] = []
        TICKET_EN_VIVO['cliente_nombre'] = ''
        TICKET_EN_VIVO['subtotal'] = 0
        TICKET_EN_VIVO['total'] = 0

        messages.success(
            request,
            f'Cobro completado para {cliente_nombre}: {len(items)} película(s) rentada(s) por un total de ${total_general}.'
        )
    except ValueError as ve:
        messages.error(request, str(ve))
    except Exception as e:
        messages.error(request, f'Error al procesar la renta (transacción revertida): {e}')

    return redirect('panel_caja')


@login_required
@require_POST
def devolver_renta(request, renta_id):
    if es_cliente(request.user) or not request.user.has_perm('app_peliculas.view_pelicula'):
        return redirect('pantalla_cliente')

    try:
        with transaction.atomic():
            renta = Renta.objects.select_for_update().get(id=renta_id)
            if renta.estado == 'Devuelta':
                messages.warning(request, 'Esta renta ya había sido devuelta.')
                return redirect('panel_caja')

            pelicula = Pelicula.objects.select_for_update().get(id=renta.pelicula.id)
            pelicula.cantidad += renta.cantidad
            pelicula.save()

            renta.estado = 'Devuelta'
            renta.fecha_devolucion_real = timezone.now()
            renta.save()

        messages.success(
            request,
            f'Devolución registrada: +{renta.cantidad} copia(s) de "{pelicula.titulo}" reingresadas al stock.'
        )
    except Exception as e:
        messages.error(request, f'Error al registrar devolución: {e}')

    return redirect('panel_caja')


# ==========================================================================
# 3. ADMINISTRACIÓN DE USUARIOS Y PRIVILEGIOS (CAJERO / ADMIN / CLIENTE)
# ==========================================================================

def _obtener_permisos_pelicula():
    content_type = ContentType.objects.get_for_model(Pelicula)
    return {
        'select': Permission.objects.get(content_type=content_type, codename='view_pelicula'),
        'insert': Permission.objects.get(content_type=content_type, codename='add_pelicula'),
        'update': Permission.objects.get(content_type=content_type, codename='change_pelicula'),
        'delete': Permission.objects.get(content_type=content_type, codename='delete_pelicula'),
    }


@login_required
def administrar_usuarios(request):
    if es_cliente(request.user):
        return redirect('pantalla_cliente')

    if not request.user.is_staff:
        messages.error(request, 'Acceso denegado: solo administradores pueden gestionar usuarios.')
        return redirect('lista_peliculas')

    permisos_map = _obtener_permisos_pelicula()
    grupo_cliente = _obtener_grupo_cliente()
    cliente_existente = next((u for u in User.objects.all() if es_cliente(u)), None)

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        rol_preset = request.POST.get('rol_preset', 'personalizado')

        if not username or not password:
            messages.error(request, 'Debes ingresar usuario y contraseña.')
            return redirect('administrar_usuarios')

        if User.objects.filter(username=username).exists():
            messages.error(request, f'El usuario "{username}" ya existe.')
            return redirect('administrar_usuarios')

        if rol_preset == 'cliente' and cliente_existente is not None:
            messages.error(
                request,
                f'Ya existe una cuenta de Pantalla de Cliente ("{cliente_existente.username}"). Solo se permite 1 usuario con este rol.'
            )
            return redirect('administrar_usuarios')

        nuevo_usuario = User.objects.create_user(username=username, password=password)

        if rol_preset == 'cliente':
            nuevo_usuario.is_staff = False
            nuevo_usuario.save()
            nuevo_usuario.groups.add(grupo_cliente)
        elif rol_preset == 'admin':
            nuevo_usuario.is_staff = True
            nuevo_usuario.save()
            nuevo_usuario.user_permissions.add(
                permisos_map['select'], permisos_map['insert'],
                permisos_map['update'], permisos_map['delete']
            )
        elif rol_preset == 'cajero':
            nuevo_usuario.is_staff = False
            nuevo_usuario.save()
            nuevo_usuario.user_permissions.add(permisos_map['select'])
        else:
            nuevo_usuario.is_staff = (request.POST.get('es_admin') == 'on')
            nuevo_usuario.save()
            if request.POST.get('perm_select'):
                nuevo_usuario.user_permissions.add(permisos_map['select'])
            if request.POST.get('perm_insert'):
                nuevo_usuario.user_permissions.add(permisos_map['insert'])
            if request.POST.get('perm_update'):
                nuevo_usuario.user_permissions.add(permisos_map['update'])
            if request.POST.get('perm_delete'):
                nuevo_usuario.user_permissions.add(permisos_map['delete'])

        messages.success(request, f'Usuario "{username}" creado correctamente.')
        return redirect('administrar_usuarios')

    usuarios_info = []
    for u in User.objects.all().order_by('id'):
        p_select = u.has_perm('app_peliculas.view_pelicula')
        p_insert = u.has_perm('app_peliculas.add_pelicula')
        p_update = u.has_perm('app_peliculas.change_pelicula')
        p_delete = u.has_perm('app_peliculas.delete_pelicula')

        if u.is_superuser or u.is_staff:
            rol_etiqueta = 'Administrador'
            rol_clase = 'admin'
        elif es_cliente(u):
            rol_etiqueta = 'Pantalla Cliente (Única)'
            rol_clase = 'cliente'
        elif p_select and not (p_insert or p_update or p_delete):
            rol_etiqueta = 'Cajero (POS)'
            rol_clase = 'cajero'
        else:
            rol_etiqueta = 'Personalizado'
            rol_clase = 'custom'

        usuarios_info.append({
            'obj': u,
            'p_select': p_select,
            'p_insert': p_insert,
            'p_update': p_update,
            'p_delete': p_delete,
            'rol_etiqueta': rol_etiqueta,
            'rol_clase': rol_clase,
        })

    return render(
        request,
        'app_peliculas/admin_usuarios.html',
        {
            'usuarios_info': usuarios_info,
            'cliente_existente': cliente_existente,
        }
    )


@login_required
@require_POST
def actualizar_permisos(request, user_id):
    if not request.user.is_staff:
        return redirect('lista_peliculas')

    usuario = get_object_or_404(User, id=user_id)
    if usuario.is_superuser:
        messages.error(request, 'No se pueden modificar los permisos del superusuario principal.')
        return redirect('administrar_usuarios')

    permisos_map = _obtener_permisos_pelicula()
    grupo_cliente = _obtener_grupo_cliente()

    acciones = [
        ('perm_select', permisos_map['select']),
        ('perm_insert', permisos_map['insert']),
        ('perm_update', permisos_map['update']),
        ('perm_delete', permisos_map['delete']),
    ]

    tiene_alguno = False
    for campo, permiso in acciones:
        if request.POST.get(campo):
            usuario.user_permissions.add(permiso)
            tiene_alguno = True
        else:
            usuario.user_permissions.remove(permiso)

    usuario.is_staff = (request.POST.get('es_admin') == 'on')
    if usuario.is_staff or tiene_alguno:
        usuario.groups.remove(grupo_cliente)
    usuario.save()

    messages.success(request, f'Privilegios de "{usuario.username}" actualizados.')
    return redirect('administrar_usuarios')


@login_required
@require_POST
def eliminar_usuario(request, user_id):
    if not request.user.is_staff:
        return redirect('lista_peliculas')

    usuario = get_object_or_404(User, id=user_id)
    if usuario == request.user or usuario.is_superuser:
        messages.error(request, 'No puedes eliminar tu propia cuenta ni al superusuario.')
        return redirect('administrar_usuarios')

    nombre = usuario.username
    usuario.delete()
    messages.success(request, f'Cuenta "{nombre}" eliminada.')
    return redirect('administrar_usuarios')


# ==========================================================================
# 4. RESPALDOS Y RESTAURACIONES DE LA BASE DE DATOS
# ==========================================================================

def obtener_ejecutable_mysql(nombre_exe):
    ruta_path = shutil.which(nombre_exe)
    if ruta_path:
        return ruta_path
    ruta_xampp = os.path.join(r"C:\xampp\mysql\bin", f"{nombre_exe}.exe")
    if os.path.exists(ruta_xampp):
        return ruta_xampp
    return nombre_exe


def es_admin(user):
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(es_admin)
def panel_respaldos(request):
    return render(request, 'app_peliculas/respaldos.html')


@login_required
@user_passes_test(es_admin)
def crear_respaldo(request):
    db = settings.DATABASES['default']
    mysqldump_path = obtener_ejecutable_mysql('mysqldump')

    fecha = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    nombre_archivo = f"respaldo_{db['NAME']}_{fecha}.sql"

    comando = [
        mysqldump_path,
        f"--host={db.get('HOST', 'localhost')}",
        f"--port={db.get('PORT', '3306')}",
        f"--user={db['USER']}",
        "--routines",
        "--triggers",
        "--single-transaction",
        db['NAME']
    ]

    if db.get('PASSWORD'):
        comando.insert(4, f"--password={db['PASSWORD']}")

    try:
        resultado = subprocess.run(comando, capture_output=True, text=True, check=True, encoding='utf-8')
        response = HttpResponse(resultado.stdout, content_type='application/sql; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{nombre_archivo}"'
        return response
    except FileNotFoundError:
        messages.error(request, "No se encontró 'mysqldump'. Verifica que XAMPP/MySQL esté instalado.")
        return redirect('panel_respaldos')
    except subprocess.CalledProcessError as e:
        messages.error(request, f"Error al generar respaldo: {e.stderr}")
        return redirect('panel_respaldos')


@login_required
@user_passes_test(es_admin)
def restaurar_respaldo(request):
    if request.method == 'POST' and request.FILES.get('archivo_sql'):
        archivo = request.FILES['archivo_sql']

        if not archivo.name.endswith('.sql'):
            messages.error(request, "Por favor sube un archivo válido con extensión .sql")
            return redirect('panel_respaldos')

        db = settings.DATABASES['default']
        mysql_path = obtener_ejecutable_mysql('mysql')

        comando = [
            mysql_path,
            f"--host={db.get('HOST', 'localhost')}",
            f"--port={db.get('PORT', '3306')}",
            f"--user={db['USER']}",
            db['NAME']
        ]

        if db.get('PASSWORD'):
            comando.insert(4, f"--password={db['PASSWORD']}")

        try:
            contenido_sql = archivo.read().decode('utf-8')
            subprocess.run(comando, input=contenido_sql, text=True, check=True, capture_output=True, encoding='utf-8')
            messages.success(request, f"Base de datos restaurada correctamente desde '{archivo.name}'.")
        except Exception as e:
            error_msg = e.stderr if hasattr(e, 'stderr') and e.stderr else str(e)
            messages.error(request, f"Error al restaurar la base de datos: {error_msg}")

    return redirect('panel_respaldos')