import os #Respaldos y Restauraciones
import shutil
import subprocess

from datetime import datetime
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpResponse
from django.shortcuts import render, redirect #Aqui termina lo de Respaldos y Restauraciones


from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect

from .models import Pelicula


# ==========================================================================
# 0. AUTENTICACIÓN (LOGIN / LOGOUT)
# ==========================================================================

def iniciar_sesion(request):
    if request.user.is_authenticated:
        return redirect('lista_peliculas')

    if request.method == 'POST':
        usuario = request.POST.get('username')
        contrasena = request.POST.get('password')
        user = authenticate(request, username=usuario, password=contrasena)

        if user is not None:
            login(request, user)
            return redirect('lista_peliculas')
        else:
            messages.error(request, 'Usuario o contraseña incorrectos.')

    return render(request, 'app_peliculas/login.html')


def cerrar_sesion(request):
    logout(request)
    return redirect('login')


# ==========================================================================
# 1. REGISTRAR Y EDITAR PELÍCULAS (CREATE / UPDATE)
# ==========================================================================

@login_required
def lista_peliculas(request):
    if request.method == 'POST':
        pelicula_id = request.POST.get('pelicula_id')

        titulo = request.POST.get('titulo')
        genero = request.POST.get('genero')
        comentarios = request.POST.get('comentarios')
        proveedor = request.POST.get('proveedor') or 0
        cantidad = request.POST.get('cantidad') or 0
        estado = request.POST.get('estado') or 'Disponible'
        precio_renta = request.POST.get('precio_renta') or 0

        if titulo:
            if pelicula_id:
                # Validar permiso de MODIFICAR (UPDATE)
                if not request.user.has_perm('app_peliculas.change_pelicula'):
                    messages.error(request, 'No tienes permiso para modificar películas.')
                    return redirect('lista_peliculas')

                pelicula = get_object_or_404(Pelicula, id=pelicula_id)
                pelicula.titulo = titulo
                pelicula.genero = genero
                pelicula.comentarios = comentarios
                pelicula.proveedor = int(proveedor)
                pelicula.cantidad = int(cantidad)
                pelicula.estado = estado
                pelicula.precio_renta = int(precio_renta)
                pelicula.save()
                messages.success(request, 'Película actualizada correctamente.')

            else:
                # Validar permiso de AGREGAR (INSERT)
                if not request.user.has_perm('app_peliculas.add_pelicula'):
                    messages.error(request, 'No tienes permiso para agregar películas.')
                    return redirect('lista_peliculas')

                Pelicula.objects.create(
                    titulo=titulo,
                    genero=genero,
                    comentarios=comentarios,
                    proveedor=int(proveedor),
                    cantidad=int(cantidad),
                    estado=estado,
                    precio_renta=int(precio_renta),
                )
                messages.success(request, 'Película registrada correctamente.')

        return redirect('lista_peliculas')

    # Validar permiso de SELECCIÓN (SELECT) para ver el catálogo
    puede_ver = request.user.has_perm('app_peliculas.view_pelicula')
    peliculas = Pelicula.objects.all() if puede_ver else []

    return render(
        request,
        'app_peliculas/lista_peliculas.html',
        {
            'peliculas': peliculas,
            'puede_ver': puede_ver,
        }
    )


# ==========================================================================
# 2. CONSULTAR PELÍCULAS (READ / SELECT)
# ==========================================================================

@login_required
def consultar_pelicula(request):
    if not request.user.has_perm('app_peliculas.view_pelicula'):
        return JsonResponse({
            'encontrada': False,
            'mensaje': 'No tienes permiso de selección (SELECT) para consultar películas.',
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


# ==========================================================================
# 3. ELIMINAR PELÍCULAS (DELETE)
# ==========================================================================

@login_required
@require_POST
def eliminar_pelicula(request, pelicula_id):
    if not request.user.has_perm('app_peliculas.delete_pelicula'):
        messages.error(request, 'No tienes permiso para eliminar películas.')
        return redirect('lista_peliculas')

    try:
        with transaction.atomic():
            pelicula = get_object_or_404(Pelicula, id=pelicula_id)
            pelicula.delete()
            # Descomenta la línea de abajo para probar el rollback si quieren xd:
            # raise Exception("Prueba de rollback")
        messages.success(request, 'Película eliminada.')
    except Exception as e:
        messages.error(request, f'No se pudo eliminar la película (se revirtieron los cambios): {e}')

    return redirect('lista_peliculas')

# ==========================================================================
# 4. ADMINISTRACIÓN DE USUARIOS Y PRIVILEGIOS (PRÁCTICA 8 - PUNTO 4)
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
    # Solo administradores (is_staff o superuser) pueden entrar a esta ventana
    if not request.user.is_staff:
        messages.error(request, 'Acceso denegado: solo administradores pueden gestionar usuarios.')
        return redirect('lista_peliculas')

    permisos_map = _obtener_permisos_pelicula()

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        es_admin = request.POST.get('es_admin') == 'on'

        if not username or not password:
            messages.error(request, 'Debes ingresar usuario y contraseña.')
            return redirect('administrar_usuarios')

        if User.objects.filter(username=username).exists():
            messages.error(request, f'El usuario "{username}" ya existe.')
            return redirect('administrar_usuarios')

        nuevo_usuario = User.objects.create_user(username=username, password=password)
        nuevo_usuario.is_staff = es_admin
        nuevo_usuario.save()

        # Asignar los privilegios marcados en el formulario (GRANT)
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

    # Preparar datos de todos los usuarios para la tabla
    usuarios_info = []
    for u in User.objects.all().order_by('id'):
        p_select = u.has_perm('app_peliculas.view_pelicula')
        p_insert = u.has_perm('app_peliculas.add_pelicula')
        p_update = u.has_perm('app_peliculas.change_pelicula')
        p_delete = u.has_perm('app_peliculas.delete_pelicula')

        tiene_especiales = u.is_superuser or u.is_staff or p_insert or p_update or p_delete

        usuarios_info.append({
            'obj': u,
            'p_select': p_select,
            'p_insert': p_insert,
            'p_update': p_update,
            'p_delete': p_delete,
            'tiene_especiales': tiene_especiales,
        })

    return render(
        request,
        'app_peliculas/admin_usuarios.html',
        {'usuarios_info': usuarios_info}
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

    # GRANT o REVOKE según las casillas enviadas
    acciones = [
        ('perm_select', permisos_map['select']),
        ('perm_insert', permisos_map['insert']),
        ('perm_update', permisos_map['update']),
        ('perm_delete', permisos_map['delete']),
    ]

    for campo, permiso in acciones:
        if request.POST.get(campo):
            usuario.user_permissions.add(permiso)
        else:
            usuario.user_permissions.remove(permiso)

    usuario.is_staff = (request.POST.get('es_admin') == 'on')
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
# 5. RESPALDOS Y RESTAURACIONES DE LA BASE DE DATOS
# ==========================================================================

# Función auxiliar para encontrar mysqldump.exe o mysql.exe (soporta PATH y XAMPP por defecto)
def obtener_ejecutable_mysql(nombre_exe):
    ruta_path = shutil.which(nombre_exe)
    if ruta_path:
        return ruta_path
    ruta_xampp = os.path.join(r"C:\xampp\mysql\bin", f"{nombre_exe}.exe")
    if os.path.exists(ruta_xampp):
        return ruta_xampp
    return nombre_exe

# Verifica que solo administradores entren (puedes quitar el decorador @user_passes_test si aún no configuran roles)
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

    # --routines y --triggers aseguran que se guarden tus procedimientos y triggers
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