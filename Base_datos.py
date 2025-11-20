

import psycopg2
from psycopg2 import sql, Error
from datetime import datetime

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
# SQL PARA CREAR TABLAS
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
    CONSTRAINT fk_especie FOREIGN KEY (id_especie) 
        REFERENCES ESPECIES(id_especie) ON DELETE CASCADE,
    CONSTRAINT unique_identificador UNIQUE (identificador_ncbi)
);

-- Tabla ANOTACIONES (opcional pero recomendada)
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

-- Tabla ANALISIS (opcional)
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
# SQL PARA INSERTAR DATOS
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
# FUNCIONES
# ==============================================================================

def conectar_postgres():
    """
    Conecta al servidor PostgreSQL (sin especificar base de datos)
    """
    try:
        conn = psycopg2.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )
        conn.autocommit = True
        print("Conexión exitosa al servidor PostgreSQL")
        return conn
    except Error as e:
        print(f"Error al conectar al servidor PostgreSQL: {e}")
        return None


def verificar_base_datos(conn, db_name):
    """
    Verifica si la base de datos existe
    """
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (db_name,)
        )
        existe = cursor.fetchone() is not None
        cursor.close()
        return existe
    except Error as e:
        print(f"Error al verificar base de datos: {e}")
        return False


def crear_base_datos(conn, db_name):
    """
    Crea la base de datos si no existe
    """
    try:
        cursor = conn.cursor()
        cursor.execute(
            sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_name))
        )
        cursor.close()
        print(f"Base de datos '{db_name}' creada exitosamente")
        return True
    except Error as e:
        print(f"Error al crear base de datos: {e}")
        return False


def conectar_db_especies():
    """
    Conecta específicamente a la base de datos DB_Especies
    """
    try:
        conn = psycopg2.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            database=DB_CONFIG['database']
        )
        print(f"Conexión exitosa a la base de datos '{DB_CONFIG['database']}'")
        return conn
    except Error as e:
        print(f"Error al conectar a '{DB_CONFIG['database']}': {e}")
        return None


def crear_tablas(conn):
    """
    Crea todas las tablas del modelo relacional
    """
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


def insertar_datos(conn):
    """
    Inserta los datos de especies y secuencias
    """
    try:
        cursor = conn.cursor()
        
        # Insertar especies
        print("\n[*] Insertando datos en tabla ESPECIES...")
        cursor.execute(SQL_INSERT_ESPECIES)
        print(f"{cursor.rowcount} especies insertadas")
        
        # Insertar secuencias
        print("Insertando datos en tabla SECUENCIAS...")
        cursor.execute(SQL_INSERT_SECUENCIAS)
        print(f"{cursor.rowcount} secuencias insertadas")
        
        conn.commit()
        cursor.close()
        return True
    except Error as e:
        print(f"Error al insertar datos: {e}")
        conn.rollback()
        return False


def verificar_datos(conn):
    """
    Verifica que los datos se hayan insertado correctamente
    """
    try:
        cursor = conn.cursor()
        
        # Contar especies
        cursor.execute("SELECT COUNT(*) FROM ESPECIES")
        count_especies = cursor.fetchone()[0]
        
        # Contar secuencias
        cursor.execute("SELECT COUNT(*) FROM SECUENCIAS")
        count_secuencias = cursor.fetchone()[0]
        
        # Mostrar datos
        print("\n" + "="*60)
        print("VERIFICACIÓN DE DATOS")
        print("="*60)
        print(f"Total de especies registradas: {count_especies}")
        print(f"Total de secuencias registradas: {count_secuencias}")
        
        # Mostrar especies
        print("\n--- ESPECIES ---")
        cursor.execute("""
            SELECT id_especie, nombre_cientifico, nombre_comun, clase 
            FROM ESPECIES 
            ORDER BY id_especie
        """)
        for row in cursor.fetchall():
            print(f"  [{row[0]}] {row[1]} ({row[2]}) - Clase: {row[3]}")
        
        # Mostrar secuencias
        print("\n--- SECUENCIAS ---")
        cursor.execute("""
            SELECT s.id_secuencia, e.nombre_cientifico, s.identificador_ncbi, s.longitud
            FROM SECUENCIAS s
            JOIN ESPECIES e ON s.id_especie = e.id_especie
            ORDER BY s.id_secuencia
        """)
        for row in cursor.fetchall():
            print(f"  [{row[0]}] {row[1]} - ID: {row[2]} - Longitud: {row[3]:,} bp")
        
        cursor.close()
        return True
    except Error as e:
        print(f"Error al verificar datos: {e}")
        return False


def main():
    """
    Función principal
    """
    print("="*60)
    print("CONFIGURACIÓN DE BASE DE DATOS DB_Especies")
    print("Sesión 1 - Bioinformática")
    print("="*60)
    print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    # Paso 1: Conectar al servidor PostgreSQL
    print("\n[PASO 1] Conectando al servidor PostgreSQL...")
    conn_server = conectar_postgres()
    if not conn_server:
        print("\nNo se pudo conectar al servidor. Verifica:")
        print("  - PostgreSQL está corriendo")
        print("  - Usuario y contraseña son correctos")
        print("  - El puerto 5432 está disponible")
        return
    
    # Paso 2: Verificar si existe la base de datos
    print("\n[PASO 2] Verificando si existe la base de datos 'DB_Especies'...")
    db_existe = verificar_base_datos(conn_server, DB_CONFIG['database'])
    
    if db_existe:
        print(f"La base de datos '{DB_CONFIG['database']}' ya existe")
    else:
        print(f"La base de datos '{DB_CONFIG['database']}' no existe")
        print("Creando base de datos...")
        if not crear_base_datos(conn_server, DB_CONFIG['database']):
            conn_server.close()
            return
    
    conn_server.close()
    
    # Paso 3: Conectar a DB_Especies
    print(f"\n[PASO 3] Conectando a la base de datos '{DB_CONFIG['database']}'...")
    conn_db = conectar_db_especies()
    if not conn_db:
        return
    
    # Paso 4: Crear tablas
    print("\n[PASO 4] Creando tablas del modelo relacional...")
    if not crear_tablas(conn_db):
        conn_db.close()
        return
    
    # Paso 5: Insertar datos
    print("\n[PASO 5] Insertando datos de especies y secuencias...")
    if not insertar_datos(conn_db):
        conn_db.close()
        return
    
    # Paso 6: Verificar datos
    print("\n[PASO 6] Verificando datos insertados...")
    verificar_datos(conn_db)
    
    # Cerrar conexión
    conn_db.close()
    
    print("\n" + "="*60)
    print("PROCESO COMPLETADO EXITOSAMENTE")
    print("="*60)
    print(f"\n¡La base de datos '{DB_CONFIG['database']}' está lista para usar!")
    print("\nPuedes verificarla en pgAdmin en:")
    print(f"  Servers → PostgreSQL → Databases → {DB_CONFIG['database']}")
    print("\n" + "="*60)


if __name__ == "__main__": 
    main()