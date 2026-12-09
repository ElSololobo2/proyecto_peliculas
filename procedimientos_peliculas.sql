
USE peliculas;

-- ==========================================
-- PROCEDIMIENTO 1: BUSCAR PELICULAS
-- ==========================================

DROP PROCEDURE IF EXISTS sp_buscar_peliculas;

DELIMITER //

CREATE PROCEDURE sp_buscar_peliculas(
    IN p_titulo VARCHAR(200),
    IN p_genero VARCHAR(100),
    IN p_proveedor INT
)
BEGIN
    SELECT *
    FROM app_peliculas_pelicula
    WHERE
        (p_titulo IS NULL OR p_titulo = ''
         OR titulo LIKE CONCAT('%', p_titulo, '%'))
    AND
        (p_genero IS NULL OR p_genero = ''
         OR genero LIKE CONCAT('%', p_genero, '%'))
    AND
        (p_proveedor IS NULL OR proveedor = p_proveedor);
END //

DELIMITER ;

-- ==========================================
-- PROCEDIMIENTO 2: ACTUALIZAR EXISTENCIAS
-- ==========================================

DROP PROCEDURE IF EXISTS sp_actualizar_existencias;

DELIMITER //

CREATE PROCEDURE sp_actualizar_existencias(
    IN p_id INT,
    IN p_cantidad INT
)
BEGIN
    DECLARE v_existe INT DEFAULT 0;

    IF p_cantidad IS NULL OR p_cantidad < 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT =
        'La cantidad no puede ser negativa ni nula';
    END IF;

    SELECT COUNT(*)
    INTO v_existe
    FROM app_peliculas_pelicula
    WHERE id = p_id;

    IF v_existe = 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'La pelicula no existe';
    ELSE
        UPDATE app_peliculas_pelicula
        SET cantidad = p_cantidad
        WHERE id = p_id;

        SELECT id, titulo, cantidad
        FROM app_peliculas_pelicula
        WHERE id = p_id;
    END IF;
END //

DELIMITER ;
