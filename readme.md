# 🎬 Sistema de Control de Películas

Un proyecto desarrollado en **Django** para la gestión y control de un catálogo de películas, integrado con base de datos relacional (compatible con MySQL/MariaDB) y un entorno de trabajo colaborativo mediante Git y GitHub.

# Acceso a traves de la red local
```
XAMPP ACTIVADO
Abrimos CDM en WINDOWS:
ipconfig

Copiamos lo que tenemos en IPv4 con acceso a WIFI o ETHERNET 
Lo que tengamos en IPv4 lo vamos a usar poner en un url tanto para celular como para PC
Ejemplos:
IPhone:
http://192.168.0.175:8000
PC:
copiamos lo que esta en la terminal cuando corremos el servidor
```


## INSTRUCCIONES PARA USAR EL GITHUB PASO A PASO SI YA TIENES TODO LO DE ARRIBA:
### 1. Apunta a tu carpeta donde vas a trabajar
```
cd proyecto_peliculas
```
### 2. Necesitas usar el entorno
```powershell
  python -m venv venv
  .\venv\Scripts\activate
  ```
### 3. Descarga los cambios que hemos hecho entre todos:
```powershell
git pull origin main
```
### 4. Genera las tablas necesarias en tu base de datos ejecutando:
```powershell
python manage.py migrate
```
### 5. Ejecutar el servidor para ver que todo funcione correctamente
Inicia el servidor local de Django:
```powershell
python manage.py runserver
```
### 6. Antes de subir tus cambios:
```powershell
# 1. Verificar archivos modificados
git status

# 2. Agregar cambios
git add .

# 3. Guardar cambios localmente con un mensaje descriptivo
git commit -m "Descripción de los cambios realizados"

# 4. Enviar cambios a GitHub
git push -u origin
```

---

## 📂 Estructura del Proyecto

```text
proyecto_peliculas/
│
├── app_peliculas/             # Aplicación principal de Django
│   ├── migrations/            # Historial de migraciones de la base de datos
│   ├── templates/             # Plantillas HTML (vistas del sistema)
│   │   └── app_peliculas/
│   │       └── lista_peliculas.html
│   ├── admin.py               # Configuración del panel de administración
│   ├── apps.py                # Configuración de la app
│   ├── models.py              # Definición de los modelos de datos
│   ├── urls.py                # Rutas específicas de la aplicación
│   └── views.py               # Lógica de vistas y procesamiento de formularios
│
├── proyecto_peliculas/        # Configuración global del proyecto Django
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py            # Configuración general y de base de datos
│   ├── urls.py                # Rutas principales del proyecto
│   └── wsgi.py
│
├── venv/                      # Entorno virtual de Python (ignorado por Git)
└── manage.py                  # Script de gestión y comandos de Django
```

---

## 🚀 Requisitos Previos

Antes de ejecutar el proyecto en tu computadora, asegúrate de tener instalado:
* **Python** (versión 3.x recomendada)
* **Git**
* Un servidor de base de datos local como **MariaDB** o **MySQL**

---

## ⚙️ Configuración del Entorno Local (Paso a Paso)

Sigue estos pasos para clonar y poner en marcha el proyecto en tu equipo:
******
🐻🪿IMPORTANTE 🐢🦆
* Cuando coloques cambios, para no tener errores tienes que usar 
```
cd proyecto_peliculas
```
para que estes en la carpeta de proyectos.
* Antes de empezar tienes que descargar esto: https://git--scm-com.translate.goog/install/windows?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=tc 
* Descargar el git for windows/x64 Setup. Instalalo sin modificar nada, dale a continuar tal y como dice en la instalación.
* Cuando vas a realizar un cambio por primera vez no te dejará, porque no tienes tu usuario y contraseña configurados. Entra en el cmd y coloca los datos de tu cuenta de github:
```
git config --global user.name "ElSololobo2"
git config --global user.email "tu_correo@example.com"
```
Despues de esto pon el siguiente codigo:
```
git config --global --list
```
Y veras si tu usuario y contrase;a estan configurados correctamente.
* Cada que entres a realizar alguna modificación tienes que poner el siguiente código 
``` venv\Scripts\activate``` 
para que no tengas errores.
******
### 1. Clonar el repositorio
Abre tu terminal y clona el proyecto desde GitHub:
```bash
git clone https://github.com/ElSololobo2/proyecto_peliculas.git
cd proyecto_peliculas
```

### 2. Crear y activar el entorno virtual
* **En Windows (PowerShell):**
  ```powershell
  python -m venv venv
  .\venv\Scripts\activate
  ```
  *(Nota: Si PowerShell bloquea la activación, ejecuta una vez como Administrador: `Set-ExecutionPolicy Unrestricted -Scope CurrentUser`)*

### 3. Instalar las dependencias
Con el entorno virtual activo (`(venv)`), instala Django y el conector de base de datos:
```powershell
pip install django mysqlclient
```

### 4. Configurar la Base de Datos
1. Abre tu gestor de base de datos (MariaDB/MySQL) y crea una base de datos vacía llamada `peliculas`:
   ```sql
   CREATE DATABASE peliculas;
   ```
2. Asegúrate de configurar las credenciales correctas en el archivo `proyecto_peliculas/settings.py` dentro de la sección `DATABases`.

### 5. Aplicar migraciones
Genera las tablas necesarias en tu base de datos ejecutando:
```powershell
python manage.py migrate
```

### 6. Ejecutar el servidor de desarrollo
Inicia el servidor local de Django:
```powershell
python manage.py runserver
```
Abre tu navegador y entra a: `http://127.0.0.1:8000/`

---

## 🔄 Guía rápida para Git (Trabajo en equipo)

Cada vez que realices cambios en el código y quieras subirlos para compartirlos con tu equipo, utiliza la siguiente secuencia en tu terminal:

```powershell
# 1. Verificar archivos modificados
git status

# 2. Agregar cambios
git add .

# 3. Guardar cambios localmente con un mensaje descriptivo
git commit -m "Descripción de los cambios realizados"

# 4. Enviar cambios a GitHub
git push origin main
```

### Para descargar los cambios más recientes que haya subido tu compañero:
```powershell
git pull origin main
```
