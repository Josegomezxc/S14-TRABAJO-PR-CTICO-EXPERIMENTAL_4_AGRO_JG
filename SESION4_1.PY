import psycopg2
import pandas as pd
import matplotlib.pyplot as plt
import os
from psycopg2 import Error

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
# SQL PARA LA VISTA (Aseguramos que la vista exista antes de consultarla)
# ==============================================================================
SQL_CREATE_VIEW = """
-- Crear o Reemplazar la vista comparacion_gc usando la tabla SECUENCIAS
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
# FUNCIONES
# ==============================================================================

def conectar_db_especies():
    """Intenta conectar a la base de datos DB_Especies."""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print(f"❌ Error al conectar a la base de datos '{DB_CONFIG['database']}': {e}")
        return None

def asegurar_vista(conn):
    """Ejecuta el SQL para crear/reemplazar la vista 'comparacion_gc'."""
    try:
        cursor = conn.cursor()
        cursor.execute(SQL_CREATE_VIEW)
        conn.commit()
        cursor.close()
        print("✅ Vista 'comparacion_gc' asegurada (creada/reemplazada).")
        return True
    except Error as e:
        print(f"❌ Error al crear la vista: {e}")
        conn.rollback()
        return False

def generar_analisis_y_artefactos(conn):
    """Consulta la vista, genera gráfico y exporta CSV."""
    
    print("\n[*] Consultando la vista 'comparacion_gc'...")
    query = "SELECT especie, contenido_gc_aprox FROM comparacion_gc ORDER BY contenido_gc_aprox DESC;"
    
    try:
        # 1. CONSULTAR Y MANEJAR DATOS con pandas
        df = pd.read_sql(query, conn)
        
        if df.empty:
            print("⚠️ La vista 'comparacion_gc' no devolvió resultados. Verifica los datos.")
            return

        # 2. EXPORTAR a CSV
        csv_filename = "comparacion_gc_resultados.csv"
        df.to_csv(csv_filename, index=False)
        print(f"\n✅ Archivo CSV exportado: '{os.path.abspath(csv_filename)}'")
        
        print("\n--- Vista Previa de los Datos ---")
        print(df.to_markdown(index=False))

        # 3. GENERAR GRÁFICO DE BARRAS
        print("\n[*] Generando gráfico de barras (comparacion_gc_grafico.png)...")
        
        especies = df['especie']
        gc_values = df['contenido_gc_aprox']
        
        plt.figure(figsize=(10, 6))
        bars = plt.bar(especies, gc_values, color=['#F8AFA6', '#009FB7']) 
        
        # Añadir etiquetas de valor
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
        print(f"✅ Gráfico exportado: '{os.path.abspath(chart_filename)}'")
        
        # Opcional: plt.show()
        
    except Error as e:
        print(f"❌ Error al consultar o analizar la vista: {e}")
    except Exception as e:
        print(f"❌ Error al generar el gráfico o CSV: {e}")


# ==============================================================================
# FUNCIÓN PRINCIPAL
# ==============================================================================

def main():
    print("="*60)
    print("ACTIVIDAD 3: GENERACIÓN DE ARTEFACTOS DE ANÁLISIS")
    print("="*60)
    
    conn = conectar_db_especies()
    if conn is None:
        return
        
    # Asegurar que la vista esté correctamente definida
    if not asegurar_vista(conn):
        conn.close()
        return

    # Generar el CSV y el gráfico
    generar_analisis_y_artefactos(conn)
    
    conn.close()
    
    print("\n" + "="*60)
    print("PROCESO COMPLETADO.")
    print("Archivos CSV y PNG listos para el informe.")
    print("="*60)

if __name__ == "__main__":
    main()