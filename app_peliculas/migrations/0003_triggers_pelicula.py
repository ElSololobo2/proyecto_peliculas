from django.db import migrations


TRG_INSERT_FORWARD = """
DROP TRIGGER IF EXISTS trg_pelicula_before_insert;
CREATE TRIGGER trg_pelicula_before_insert
BEFORE INSERT ON app_peliculas_pelicula
FOR EACH ROW
BEGIN
    IF NEW.cantidad < 0 THEN
        SET NEW.cantidad = 0;
    END IF;

    IF NEW.precio_renta < 0 THEN
        SET NEW.precio_renta = 0;
    END IF;

    IF NEW.cantidad = 0 THEN
        SET NEW.estado = 'Agotado';
    ELSEIF NEW.cantidad <= 3 THEN
        SET NEW.estado = 'Pocas unidades';
    ELSE
        SET NEW.estado = 'Disponible';
    END IF;
END;
"""

TRG_INSERT_REVERSE = """
DROP TRIGGER IF EXISTS trg_pelicula_before_insert;
"""

TRG_UPDATE_FORWARD = """
DROP TRIGGER IF EXISTS trg_pelicula_before_update;
CREATE TRIGGER trg_pelicula_before_update
BEFORE UPDATE ON app_peliculas_pelicula
FOR EACH ROW
BEGIN
    IF NEW.cantidad < 0 THEN
        SET NEW.cantidad = 0;
    END IF;

    IF NEW.precio_renta < 0 THEN
        SET NEW.precio_renta = 0;
    END IF;

    IF NEW.cantidad = 0 THEN
        SET NEW.estado = 'Agotado';
    ELSEIF NEW.cantidad <= 3 THEN
        SET NEW.estado = 'Pocas unidades';
    ELSE
        SET NEW.estado = 'Disponible';
    END IF;
END;
"""

TRG_UPDATE_REVERSE = """
DROP TRIGGER IF EXISTS trg_pelicula_before_update;
"""


class Migration(migrations.Migration):

    dependencies = [
        ('app_peliculas', '0002_pelicula_cantidad_pelicula_estado_and_more'),
    ]

    operations = [
        migrations.RunSQL(sql=TRG_INSERT_FORWARD, reverse_sql=TRG_INSERT_REVERSE),
        migrations.RunSQL(sql=TRG_UPDATE_FORWARD, reverse_sql=TRG_UPDATE_REVERSE),
    ]