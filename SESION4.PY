import psycopg2
from psycopg2 import sql, Error
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
import os
import sys

# ==============================================================================
# CONFIGURACIÓN DE CONEXIÓN
# ==============================================================================
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'user': 'postgres',
    'password': '123',
    'database': 'DB_Especies'
}

# ==============================================================================
# SQL PARA CREAR TABLAS (Se incluye 'contenido_gc_aprox')
# ==============================================================================
SQL_CREATE_TABLES = """
-- Tabla ESPECIES
CREATE TABLE IF NOT EXISTS ESPECIES (
    id_especie SERIAL PRIMARY KEY,
    nombre_cientifico VARCHAR(100) NOT NULL,
    nombre_comun VARCHAR(100),
    reino VARCHAR(50),
    clase VARCHAR(50),
    orden VARCHAR(50),
    familia VARCHAR(50),
    fecha_registro DATE DEFAULT CURRENT_DATE,
    CONSTRAINT unique_nombre_cientifico UNIQUE (nombre_cientifico)
);

-- Tabla SECUENCIAS
CREATE TABLE IF NOT EXISTS SECUENCIAS (
    id_secuencia SERIAL PRIMARY KEY,
    id_especie INTEGER NOT NULL,
    identificador_ncbi VARCHAR(50) NOT NULL,
    tipo_secuencia VARCHAR(50),
    gen_asociado VARCHAR(100),
    descripcion TEXT,
    secuencia_completa TEXT,
    longitud BIGINT,
    cromosoma VARCHAR(20),
    base_datos_origen VARCHAR(50),
    fecha_descarga DATE DEFAULT CURRENT_DATE,
    contenido_gc_aprox FLOAT, -- Campo de GC
    CONSTRAINT fk_especie FOREIGN KEY (id_especie) 
        REFERENCES ESPECIES(id_especie) ON DELETE CASCADE,
    CONSTRAINT unique_identificador UNIQUE (identificador_ncbi)
);

-- Tablas ANOTACIONES y ANALISIS
CREATE TABLE IF NOT EXISTS ANOTACIONES (
    id_anotacion SERIAL PRIMARY KEY,
    id_secuencia INTEGER NOT NULL,
    tipo_anotacion VARCHAR(50),
    posicion_inicio INTEGER,
    posicion_fin INTEGER,
    descripcion_funcion TEXT,
    CONSTRAINT fk_secuencia_anotacion FOREIGN KEY (id_secuencia) 
        REFERENCES SECUENCIAS(id_secuencia) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS ANALISIS (
    id_analisis SERIAL PRIMARY KEY,
    id_secuencia INTEGER NOT NULL,
    tipo_analisis VARCHAR(100),
    fecha_analisis DATE DEFAULT CURRENT_DATE,
    resultados TEXT,
    score FLOAT,
    CONSTRAINT fk_secuencia_analisis FOREIGN KEY (id_secuencia) 
        REFERENCES SECUENCIAS(id_secuencia) ON DELETE CASCADE
);

-- Crear índices para mejorar rendimiento
CREATE INDEX IF NOT EXISTS idx_secuencias_especie ON SECUENCIAS(id_especie);
CREATE INDEX IF NOT EXISTS idx_anotaciones_secuencia ON ANOTACIONES(id_secuencia);
CREATE INDEX IF NOT EXISTS idx_analisis_secuencia ON ANALISIS(id_secuencia);
"""

# ==============================================================================
# SQL PARA CREAR EL TRIGGER (Longitud mínima de 100 bases)
# ==============================================================================
SQL_CREATE_TRIGGER = """
-- 1. Crear la función del Trigger: Valida que la longitud sea >= 100
CREATE OR REPLACE FUNCTION validar_longitud_secuencia()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.longitud < 100 THEN
        RAISE EXCEPTION 'ERROR: La longitud de la secuencia (campo "longitud") debe ser de al menos 100 bases. Longitud ingresada: %', NEW.longitud
        USING HINT = 'Por favor, ajusta el valor del campo "longitud" para que sea >= 100.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 2. Crear el Trigger, asociado a la tabla SECUENCIAS
CREATE OR REPLACE TRIGGER check_longitud_minima
BEFORE INSERT OR UPDATE ON SECUENCIAS
FOR EACH ROW
EXECUTE FUNCTION validar_longitud_secuencia();
"""

# ==============================================================================
# SQL PARA INSERTAR DATOS INICIALES
# ==============================================================================
SQL_INSERT_ESPECIES = """
INSERT INTO ESPECIES (id_especie, nombre_cientifico, nombre_comun, reino, clase, orden, familia, fecha_registro)
VALUES
    (1, 'Sus scrofa', 'Cerdo doméstico', 'Animalia', 'Mammalia', 'Artiodactyla', 'Suidae', CURRENT_DATE),
    (2, 'Danio rerio', 'Pez cebra', 'Animalia', 'Actinopterygii', 'Cypriniformes', 'Cyprinidae', CURRENT_DATE)
ON CONFLICT (nombre_cientifico) DO NOTHING;
"""

SQL_INSERT_SECUENCIAS = """
INSERT INTO SECUENCIAS (id_secuencia, id_especie, identificador_ncbi, tipo_secuencia,
                        descripcion, longitud, base_datos_origen, fecha_descarga)
VALUES 
    (1, 1, 'AEMK02000452.1', 'DNA genomico',
     'Secuencia de CERDO (Sus scrofa)', 66633712,
     'Ensembl', CURRENT_DATE),
    (2, 2, 'ALT_CTG8_1_12', 'DNA genomico',
     'Secuencia de PEZ CEBRA (Danio rerio)', 305732085,
     'Ensembl', CURRENT_DATE)
ON CONFLICT (identificador_ncbi) DO NOTHING;
"""

# ==============================================================================
# SQL PARA PREPARACIÓN DE DATOS Y VISTA (CORREGIDO)
# ==============================================================================
# Nueva constante para eliminar la vista, crucial para evitar errores de dependencia.
SQL_DROP_VIEW = "DROP VIEW IF EXISTS comparacion_gc CASCADE;"

SQL_ALTER_AND_UPDATE_DATA = """
-- 1. Añadir la columna 'contenido_gc_aprox' si no existe (Bloque DO para manejo de errores/existencia)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'secuencias'::regclass AND attname = 'contenido_gc_aprox') THEN
        ALTER TABLE SECUENCIAS ADD COLUMN contenido_gc_aprox FLOAT;
        RAISE NOTICE 'Columna contenido_gc_aprox añadida a la tabla SECUENCIAS.';
    END IF;
END
$$;

-- 2. Actualizar las secuencias con datos GC aproximados (Corregido: sin RAISE NOTICE)
UPDATE SECUENCIAS
SET contenido_gc_aprox = 42.0 -- ~42% para Cerdo
WHERE id_secuencia = 1; 

UPDATE SECUENCIAS
SET contenido_gc_aprox = 40.0 -- ~40% para Pez Cebra
WHERE id_secuencia = 2;
"""

SQL_CREATE_VIEW = """
-- 3. Crear o Reemplazar la vista comparacion_gc
CREATE OR REPLACE VIEW comparacion_gc AS
SELECT
    E.nombre_cientifico AS especie,
    S.identificador_ncbi AS id_secuencia,
    S.longitud,
    S.contenido_gc_aprox
FROM 
    SECUENCIAS S
JOIN 
    ESPECIES E ON S.id_especie = E.id_especie
ORDER BY 
    E.nombre_cientifico;
"""

# ==============================================================================
# FUNCIONES DE CONEXIÓN Y SETUP
# ==============================================================================

def conectar_postgres(use_db=False):
    """Conecta al servidor PostgreSQL (True para DB_Especies, False para servidor)."""
    db_params = DB_CONFIG.copy()
    if not use_db:
        db_params.pop('database') 
        
    try:
        conn = psycopg2.connect(**db_params)
        conn.autocommit = not use_db
        print(f"Conexión exitosa al {'servidor' if not use_db else DB_CONFIG['database']}")
        return conn
    except Error as e:
        print(f"Error al conectar: {e}")
        return None

def verificar_base_datos(conn, db_name):
    """Verifica si la base de datos existe."""
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
        existe = cursor.fetchone() is not None
        cursor.close()
        return existe
    except Error as e:
        print(f"Error al verificar base de datos: {e}")
        return False

def crear_base_datos(conn, db_name):
    """Crea la base de datos si no existe."""
    try:
        cursor = conn.cursor()
        cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_name)))
        cursor.close()
        print(f"Base de datos '{db_name}' creada exitosamente")
        return True
    except Error as e:
        print(f"Error al crear base de datos: {e}")
        return False

def crear_tablas(conn):
    """Crea todas las tablas del modelo relacional."""
    try:
        cursor = conn.cursor()
        cursor.execute(SQL_CREATE_TABLES)
        conn.commit()
        cursor.close()
        print("Tablas creadas exitosamente")
        return True
    except Error as e:
        print(f"Error al crear tablas: {e}")
        conn.rollback()
        return False

def crear_trigger(conn):
    """Crea la función y el trigger para validar la longitud de la secuencia."""
    try:
        cursor = conn.cursor()
        cursor.execute(SQL_CREATE_TRIGGER)
        conn.commit()
        cursor.close()
        print("Trigger 'check_longitud_minima' creado exitosamente en SECUENCIAS")
        return True
    except Error as e:
        print(f"Error al crear el trigger: {e}")
        conn.rollback()
        return False

def insertar_datos(conn):
    """Inserta los datos de especies y secuencias."""
    try:
        cursor = conn.cursor()
        print("\n[*] Insertando datos en tabla ESPECIES...")
        cursor.execute(SQL_INSERT_ESPECIES)
        print(f"{cursor.rowcount} especies insertadas o ya existentes")
        
        print("Insertando datos en tabla SECUENCIAS...")
        cursor.execute(SQL_INSERT_SECUENCIAS)
        print(f"{cursor.rowcount} secuencias insertadas o ya existentes")
        
        conn.commit()
        cursor.close()
        return True
    except Error as e:
        print(f"Error al insertar datos: {e}")
        conn.rollback()
        return False

# ==============================================================================
# FUNCIONES DE ANÁLISIS (Bloque de preparación de datos corregido)
# ==============================================================================

def preparar_datos_y_vista(conn):
    """Añade columna, actualiza datos y crea la vista."""
    try:
        cursor = conn.cursor()
        
        # 1. ELIMINAR LA VISTA PRIMERO (Solución al error anterior)
        print("\n[*] Eliminando vista antigua 'comparacion_gc' si existe...")
        cursor.execute(SQL_DROP_VIEW)
        conn.commit()
        
        # 2. Ejecutar la modificación de la tabla (ADD COLUMN y UPDATE)
        print("[*] Preparando datos (ALTER TABLE y UPDATE)...")
        cursor.execute(SQL_ALTER_AND_UPDATE_DATA)
        conn.commit()
        
        print("Datos de contenido_gc_aprox actualizados.") 
        
        # 3. Recrear la vista con la nueva columna
        print("[*] Creando o reemplazando la vista 'comparacion_gc'...")
        cursor.execute(SQL_CREATE_VIEW)
        conn.commit()
        
        cursor.close()
        print("Preparación de datos y vista completada.")
        return True
    except Error as e:
        print(f"Error en la preparación de datos/vista: {e}")
        conn.rollback()
        return False

def consultar_vista_y_analizar(conn):
    """Consulta la vista, genera gráfico y exporta CSV."""
    try:
        print("\n[*] Consultando la vista 'comparacion_gc'...")
        
        # 1. Consultar la vista
        query = "SELECT especie, id_secuencia, contenido_gc_aprox FROM comparacion_gc;"
        
        # Usar pandas para leer directamente los resultados de la consulta
        df = pd.read_sql(query, conn)
        
        if df.empty:
            print("La vista 'comparacion_gc' no devolvió resultados.")
            return

        print("\n--- Resultados de la Consulta (Para CSV) ---")
        print(df.to_markdown(index=False))

        # 2. Exportar los resultados a .csv
        csv_filename = "comparacion_gc_resultados.csv"
        df.to_csv(csv_filename, index=False)
        print(f"\n✅ Resultados exportados a '{os.path.abspath(csv_filename)}'")
        
        # 3. Crear un gráfico de barras
        print("\n[*] Generando gráfico de barras...")
        
        # Configurar los datos para el gráfico
        especies = df['especie']
        gc_values = df['contenido_gc_aprox']
        
        plt.figure(figsize=(10, 6))
        bars = plt.bar(especies, gc_values, color=['#F8AFA6', '#009FB7']) 
        
        for bar in bars:
            yval = bar.get_height()
            plt.text(bar.get_x() + bar.get_width()/2, yval + 0.5, f'{yval}%', ha='center', va='bottom', fontweight='bold')
            
        plt.title('Comparación del Contenido GC Aproximado por Especie', fontsize=14)
        plt.xlabel('Especie', fontsize=12)
        plt.ylabel('Contenido GC Aproximado (%)', fontsize=12)
        plt.ylim(0, max(gc_values) * 1.2)
        plt.grid(axis='y', linestyle='--', alpha=0.7)
        
        # Exportar el gráfico
        chart_filename = "comparacion_gc_grafico.png"
        plt.savefig(chart_filename)
        print(f"✅ Gráfico exportado a '{os.path.abspath(chart_filename)}'")
        
        # plt.show() # Descomentar para ver la gráfica si se ejecuta localmente
        
        return True
    except Error as e:
        print(f"Error al consultar o analizar la vista: {e}")
        return False
    except Exception as e:
        print(f"Error al generar el gráfico o CSV: {e}")
        return False

# ==============================================================================
# FUNCIÓN PRINCIPAL
# ==============================================================================

def main():
    print("="*60)
    print("CONFIGURACIÓN Y ANÁLISIS DE BASE DE DATOS BIOINFORMÁTICA")
    print("============================================================")
    
    # Paso 1 & 2: Conectar al servidor y verificar/crear DB
    print("\n[PASO 1-2] Conectando al servidor y verificando DB...")
    conn_server = conectar_postgres(use_db=False)
    if not conn_server: sys.exit(1)
    
    db_name = DB_CONFIG['database']
    if not verificar_base_datos(conn_server, db_name):
        crear_base_datos(conn_server, db_name)
    conn_server.close()
    
    # Paso 3: Conectar a DB_Especies
    print(f"\n[PASO 3] Conectando a la base de datos '{db_name}'...")
    conn_db = conectar_postgres(use_db=True)
    if not conn_db: sys.exit(1)
    
    # Paso 4: Crear tablas
    print("\n[PASO 4] Creando tablas del modelo relacional...")
    if not crear_tablas(conn_db):
        conn_db.close(); sys.exit(1)
    
    # Paso 4.5: Crear Trigger de validación
    print("\n[PASO 4.5] Creando Trigger de validación de longitud...")
    if not crear_trigger(conn_db):
        conn_db.close(); sys.exit(1)
    
    # Paso 5: Insertar datos
    print("\n[PASO 5] Insertando datos de especies y secuencias...")
    if not insertar_datos(conn_db):
        conn_db.close(); sys.exit(1)
        
    # Paso 6: Preparar datos de GC y Crear la Vista (Bloque corregido)
    print("\n[PASO 6] Preparando datos de GC y creando la vista...")
    if not preparar_datos_y_vista(conn_db):
        conn_db.close(); sys.exit(1)

    # Paso 7: Consultar, analizar, graficar y exportar
    print("\n[PASO 7] Ejecutando consulta, análisis y exportación...")
    consultar_vista_y_analizar(conn_db)
    
    # Cerrar conexión
    conn_db.close()
    
    print("\n" + "="*60)
    print("PROCESO COMPLETADO EXITOSAMENTE")
    print("Se generaron los archivos 'comparacion_gc_resultados.csv' y 'comparacion_gc_grafico.png'")
    print("============================================================")

if __name__ == "__main__":
    main()