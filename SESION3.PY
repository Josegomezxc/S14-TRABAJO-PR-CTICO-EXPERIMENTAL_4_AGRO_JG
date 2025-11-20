
import psycopg2
from psycopg2 import Error
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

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
# CONSULTAS SQL
# ==============================================================================

# Consulta 1: Longitud de cada secuencia con información de especie
SQL_LONGITUDES_BASICO = """
SELECT 
    s.id_secuencia,
    s.identificador_ncbi,
    e.nombre_cientifico AS especie,
    e.nombre_comun,
    s.longitud,
    s.tipo_secuencia
FROM SECUENCIAS s
JOIN ESPECIES e ON s.id_especie = e.id_especie
ORDER BY s.longitud DESC;
"""

# Consulta 2: Estadísticas por especie (promedios y valores extremos)
SQL_ESTADISTICAS_ESPECIE = """
SELECT 
    e.nombre_cientifico AS especie,
    e.nombre_comun,
    COUNT(s.id_secuencia) AS num_secuencias,
    AVG(s.longitud) AS longitud_promedio,
    MIN(s.longitud) AS longitud_minima,
    MAX(s.longitud) AS longitud_maxima,
    STDDEV(s.longitud) AS desviacion_estandar,
    SUM(s.longitud) AS longitud_total
FROM ESPECIES e
LEFT JOIN SECUENCIAS s ON e.id_especie = s.id_especie
GROUP BY e.id_especie, e.nombre_cientifico, e.nombre_comun
ORDER BY longitud_promedio DESC;
"""

# Consulta 3: Comparación detallada entre especies
SQL_COMPARACION_ESPECIES = """
SELECT 
    e.nombre_cientifico AS especie,
    s.identificador_ncbi,
    s.longitud,
    s.longitud - AVG(s.longitud) OVER (PARTITION BY e.id_especie) AS diferencia_promedio,
    ROUND(
        (s.longitud::NUMERIC / AVG(s.longitud) OVER (PARTITION BY e.id_especie) - 1) * 100, 
        2
    ) AS porcentaje_diferencia
FROM SECUENCIAS s
JOIN ESPECIES e ON s.id_especie = e.id_especie
ORDER BY e.nombre_cientifico, s.longitud DESC;
"""

# Consulta 4: Ranking de secuencias más largas
SQL_TOP_SECUENCIAS = """
SELECT 
    ROW_NUMBER() OVER (ORDER BY s.longitud DESC) AS ranking,
    e.nombre_cientifico AS especie,
    s.identificador_ncbi,
    s.longitud,
    s.descripcion
FROM SECUENCIAS s
JOIN ESPECIES e ON s.id_especie = e.id_especie
ORDER BY s.longitud DESC
LIMIT 10;
"""

# Consulta 5: Distribución de longitudes por clase taxonómica
SQL_DISTRIBUCION_CLASE = """
SELECT 
    e.clase,
    COUNT(s.id_secuencia) AS num_secuencias,
    AVG(s.longitud) AS longitud_promedio,
    MIN(s.longitud) AS longitud_minima,
    MAX(s.longitud) AS longitud_maxima
FROM ESPECIES e
LEFT JOIN SECUENCIAS s ON e.id_especie = s.id_especie
GROUP BY e.clase
ORDER BY longitud_promedio DESC;
"""

# ==============================================================================
# FUNCIONES
# ==============================================================================

def conectar_db():
    """
    Conecta a la base de datos PostgreSQL
    """
    try:
        conn = psycopg2.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            database=DB_CONFIG['database']
        )
        print(f"✓ Conexión exitosa a '{DB_CONFIG['database']}'")
        return conn
    except Error as e:
        print(f"✗ Error al conectar: {e}")
        return None


def ejecutar_consulta(conn, sql, nombre_consulta):
    """
    Ejecuta una consulta SQL y devuelve los resultados
    """
    try:
        cursor = conn.cursor()
        cursor.execute(sql)
        resultados = cursor.fetchall()
        columnas = [desc[0] for desc in cursor.description]
        cursor.close()
        
        # Convertir a DataFrame de pandas para mejor visualización
        df = pd.DataFrame(resultados, columns=columnas)
        
        print(f"\n{'='*80}")
        print(f" {nombre_consulta}")
        print(f"{'='*80}")
        print(df.to_string(index=False))
        print(f"{'='*80}\n")
        
        return df
    except Error as e:
        print(f"✗ Error en consulta '{nombre_consulta}': {e}")
        return None


def generar_visualizaciones(df_estadisticas, df_longitudes):
    """
    Genera gráficos comparativos de las longitudes
    """
    try:
        # Configurar estilo
        sns.set_style("whitegrid")
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('ANÁLISIS DE LONGITUDES DE SECUENCIAS GENÉTICAS', 
                     fontsize=16, fontweight='bold', y=0.995)
        
        # =====================================================================
        # Gráfico 1: Comparación de promedios por especie
        # =====================================================================
        ax1 = axes[0, 0]
        if not df_estadisticas.empty:
            especies = df_estadisticas['especie']
            promedios = df_estadisticas['longitud_promedio']
            
            bars = ax1.bar(range(len(especies)), promedios, 
                          color=['#FF6B6B', '#4ECDC4'], alpha=0.8, edgecolor='black')
            ax1.set_xlabel('Especie', fontsize=12, fontweight='bold')
            ax1.set_ylabel('Longitud Promedio (bp)', fontsize=12, fontweight='bold')
            ax1.set_title('Longitud Promedio por Especie', fontsize=14, fontweight='bold')
            ax1.set_xticks(range(len(especies)))
            ax1.set_xticklabels(especies, rotation=45, ha='right')
            ax1.grid(axis='y', alpha=0.3)
            
            # Agregar valores encima de las barras
            for i, (bar, val) in enumerate(zip(bars, promedios)):
                height = bar.get_height()
                ax1.text(bar.get_x() + bar.get_width()/2., height,
                        f'{val:,.0f}',
                        ha='center', va='bottom', fontweight='bold')
        
        # =====================================================================
        # Gráfico 2: Comparación de valores extremos
        # =====================================================================
        ax2 = axes[0, 1]
        if not df_estadisticas.empty:
            x = range(len(df_estadisticas))
            width = 0.35
            
            ax2.bar([i - width/2 for i in x], df_estadisticas['longitud_minima'], 
                   width, label='Mínima', color='#95E1D3', alpha=0.8, edgecolor='black')
            ax2.bar([i + width/2 for i in x], df_estadisticas['longitud_maxima'], 
                   width, label='Máxima', color='#F38181', alpha=0.8, edgecolor='black')
            
            ax2.set_xlabel('Especie', fontsize=12, fontweight='bold')
            ax2.set_ylabel('Longitud (bp)', fontsize=12, fontweight='bold')
            ax2.set_title('Valores Extremos por Especie', fontsize=14, fontweight='bold')
            ax2.set_xticks(x)
            ax2.set_xticklabels(df_estadisticas['especie'], rotation=45, ha='right')
            ax2.legend(loc='upper right', fontsize=10)
            ax2.grid(axis='y', alpha=0.3)
        
        # =====================================================================
        # Gráfico 3: Distribución de longitudes
        # =====================================================================
        ax3 = axes[1, 0]
        if not df_longitudes.empty:
            for especie in df_longitudes['especie'].unique():
                data = df_longitudes[df_longitudes['especie'] == especie]['longitud']
                ax3.hist(data, alpha=0.6, label=especie, bins=10, edgecolor='black')
            
            ax3.set_xlabel('Longitud (bp)', fontsize=12, fontweight='bold')
            ax3.set_ylabel('Frecuencia', fontsize=12, fontweight='bold')
            ax3.set_title('Distribución de Longitudes', fontsize=14, fontweight='bold')
            ax3.legend(loc='upper right', fontsize=10)
            ax3.grid(axis='y', alpha=0.3)
        
        # =====================================================================
        # Gráfico 4: Box plot comparativo
        # =====================================================================
        ax4 = axes[1, 1]
        if not df_longitudes.empty:
            especies_list = df_longitudes['especie'].unique()
            data_boxplot = [df_longitudes[df_longitudes['especie'] == esp]['longitud'].values 
                           for esp in especies_list]
            
            bp = ax4.boxplot(data_boxplot, labels=especies_list, patch_artist=True,
                            widths=0.6, showmeans=True)
            
            # Colorear las cajas
            colors = ['#FF6B6B', '#4ECDC4']
            for patch, color in zip(bp['boxes'], colors):
                patch.set_facecolor(color)
                patch.set_alpha(0.7)
            
            ax4.set_xlabel('Especie', fontsize=12, fontweight='bold')
            ax4.set_ylabel('Longitud (bp)', fontsize=12, fontweight='bold')
            ax4.set_title('Box Plot - Comparación de Longitudes', fontsize=14, fontweight='bold')
            ax4.tick_params(axis='x', rotation=45)
            ax4.grid(axis='y', alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('analisis_longitudes_secuencias.png', dpi=300, bbox_inches='tight')
        print("✓ Gráficos guardados en: analisis_longitudes_secuencias.png")
        plt.show()
        
    except Exception as e:
        print(f"✗ Error al generar visualizaciones: {e}")


def generar_reporte_estadistico(df_estadisticas):
    """
    Genera un reporte estadístico detallado
    """
    print(f"\n{'='*80}")
    print("REPORTE ESTADÍSTICO DETALLADO")
    print(f"{'='*80}\n")
    
    for idx, row in df_estadisticas.iterrows():
        print(f"🧬 {row['especie']} ({row['nombre_comun']})")
        print(f"   {'─'*70}")
        print(f"   Número de secuencias: {int(row['num_secuencias'])}")
        print(f"   Longitud promedio:    {row['longitud_promedio']:,.2f} bp")
        print(f"   Longitud mínima:      {int(row['longitud_minima']):,} bp")
        print(f"   Longitud máxima:      {int(row['longitud_maxima']):,} bp")
        print(f"   Desviación estándar:  {row['desviacion_estandar']:,.2f} bp")
        print(f"   Longitud total:       {int(row['longitud_total']):,} bp")
        print(f"   Rango (max - min):    {int(row['longitud_maxima'] - row['longitud_minima']):,} bp")
        print()
    
    # Comparación entre especies
    if len(df_estadisticas) >= 2:
        print(f"{'─'*80}")
        print(" COMPARACIÓN ENTRE ESPECIES:")
        print(f"{'─'*80}")
        
        especie1 = df_estadisticas.iloc[0]
        especie2 = df_estadisticas.iloc[1]
        
        dif_promedio = abs(especie1['longitud_promedio'] - especie2['longitud_promedio'])
        porcentaje_dif = (dif_promedio / min(especie1['longitud_promedio'], 
                                              especie2['longitud_promedio'])) * 100
        
        print(f"   Diferencia en longitud promedio: {dif_promedio:,.2f} bp ({porcentaje_dif:.2f}%)")
        
        if especie1['longitud_promedio'] > especie2['longitud_promedio']:
            print(f"   → {especie1['especie']} tiene secuencias ~{porcentaje_dif:.1f}% más largas")
        else:
            print(f"   → {especie2['especie']} tiene secuencias ~{porcentaje_dif:.1f}% más largas")
        
        print()
    
    print(f"{'='*80}\n")


# ==============================================================================
# FUNCIÓN PRINCIPAL
# ==============================================================================

def main():
    """
    Función principal
    """
    print("="*80)
    print("ANÁLISIS DE LONGITUDES DE SECUENCIAS GENÉTICAS")
    print("Actividad 1 - Consultas SQL")
    print("="*80)
    
    # Conectar a la base de datos
    conn = conectar_db()
    if not conn:
        return
    
    # =========================================================================
    # CONSULTA 1: Longitudes básicas
    # =========================================================================
    df_longitudes = ejecutar_consulta(
        conn, 
        SQL_LONGITUDES_BASICO,
        "CONSULTA 1: Longitud de cada secuencia"
    )
    
    # =========================================================================
    # CONSULTA 2: Estadísticas por especie
    # =========================================================================
    df_estadisticas = ejecutar_consulta(
        conn,
        SQL_ESTADISTICAS_ESPECIE,
        "CONSULTA 2: Estadísticas por especie (promedios y valores extremos)"
    )
    
    # =========================================================================
    # CONSULTA 3: Comparación detallada
    # =========================================================================
    df_comparacion = ejecutar_consulta(
        conn,
        SQL_COMPARACION_ESPECIES,
        "CONSULTA 3: Comparación detallada entre especies"
    )
    
    # =========================================================================
    # CONSULTA 4: Top secuencias más largas
    # =========================================================================
    df_top = ejecutar_consulta(
        conn,
        SQL_TOP_SECUENCIAS,
        "CONSULTA 4: Top 10 secuencias más largas"
    )
    
    # =========================================================================
    # CONSULTA 5: Distribución por clase taxonómica
    # =========================================================================
    df_clase = ejecutar_consulta(
        conn,
        SQL_DISTRIBUCION_CLASE,
        "CONSULTA 5: Distribución de longitudes por clase taxonómica"
    )
    
    # Generar reporte estadístico
    if df_estadisticas is not None:
        generar_reporte_estadistico(df_estadisticas)
    
    # Generar visualizaciones
    if df_estadisticas is not None and df_longitudes is not None:
        print("[*] Generando visualizaciones...")
        generar_visualizaciones(df_estadisticas, df_longitudes)
    
    # Cerrar conexión
    conn.close()
    
    print("="*80)
    print("✓ ANÁLISIS COMPLETADO")
    print("="*80)
    print("\nArchivos generados:")
    print("  - analisis_longitudes_secuencias.png")
    print("="*80 + "\n")


if __name__ == "__main__":
    # Verificar dependencias
    try:
        import pandas
        import matplotlib
        import seaborn
        print("✓ Todas las librerías necesarias están instaladas\n")
    except ImportError as e:
        print(f"Falta instalar: {e.name}")
        print("Instala con: pip install pandas matplotlib seaborn")
        exit(1)
    
    main()