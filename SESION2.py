

import os
import re
from datetime import datetime

# ==============================================================================
# FUNCIONES DE EXTRACCIÓN
# ==============================================================================

def extraer_datos_fasta(filename):
    """
    Extrae ID, secuencia y especie de un archivo FASTA
    
    Returns:
        dict: Diccionario con los datos extraídos
    """
    try:
        with open(filename, 'r') as f:
            lines = f.readlines()
        
        # Extraer encabezado (primera línea con >)
        header = lines[0].strip()
        
        # Extraer ID (primera palabra después de >)
        id_secuencia = header.split()[0][1:]  # Remover el símbolo >
        
        # Extraer especie del encabezado
        especie = extraer_especie(header, filename)
        
        # Unir todas las líneas de secuencia (ignorar líneas con >)
        secuencia = ''.join(line.strip() for line in lines[1:] if not line.startswith('>'))
        
        # Calcular longitud
        longitud = len(secuencia)
        
        return {
            'archivo': filename,
            'id': id_secuencia,
            'especie': especie,
            'secuencia': secuencia,
            'longitud': longitud,
            'header_completo': header
        }
        
    except FileNotFoundError:
        print(f"✗ Error: No se encontró el archivo '{filename}'")
        return None
    except Exception as e:
        print(f"✗ Error al procesar '{filename}': {e}")
        return None


def extraer_especie(header, filename):
    """
    Extrae el nombre de la especie del encabezado o nombre de archivo
    """
    # Diccionario de patrones para identificar especies
    especies_conocidas = {
        'sus scrofa': 'Sus scrofa (Cerdo)',
        'sscrofa': 'Sus scrofa (Cerdo)',
        'pig': 'Sus scrofa (Cerdo)',
        'danio rerio': 'Danio rerio (Pez cebra)',
        'zebrafish': 'Danio rerio (Pez cebra)',
        'grcz': 'Danio rerio (Pez cebra)'
    }
    
    # Buscar en el encabezado
    header_lower = header.lower()
    for patron, especie in especies_conocidas.items():
        if patron in header_lower:
            return especie
    
    # Buscar en el nombre del archivo
    filename_lower = filename.lower()
    for patron, especie in especies_conocidas.items():
        if patron in filename_lower:
            return especie
    
    # Si contiene "especie1" es cerdo
    if 'especie1' in filename_lower:
        return 'Sus scrofa (Cerdo)'
    
    # Si contiene "especie2" es pez cebra
    if 'especie2' in filename_lower:
        return 'Danio rerio (Pez cebra)'
    
    return 'Especie desconocida'


def mostrar_datos_extraidos(datos):
    """
    Muestra los datos extraídos de forma formateada
    """
    if not datos:
        return
    
    print(f"\n{'='*70}")
    print(f"DATOS EXTRAÍDOS - {datos['archivo']}")
    print(f"{'='*70}")
    print(f"\nID de la secuencia:")
    print(f"   {datos['id']}")
    print(f"\nEspecie:")
    print(f"   {datos['especie']}")
    print(f"\nLongitud de la secuencia:")
    print(f"   {datos['longitud']:,} nucleótidos")
    print(f"\nEncabezado completo:")
    print(f"   {datos['header_completo']}")
    print(f"\nPrimeros 100 nucleótidos de la secuencia:")
    print(f"   {datos['secuencia'][:100]}...")
    print(f"\nÚltimos 100 nucleótidos de la secuencia:")
    print(f"   ...{datos['secuencia'][-100:]}")
    print(f"{'='*70}")


def guardar_datos_csv(lista_datos, output_file='datos_extraidos.csv'):
    """
    Guarda los datos extraídos en un archivo CSV
    """
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            # Encabezado
            f.write("Archivo,ID_Secuencia,Especie,Longitud,Primeros_60nt\n")
            
            # Datos
            for datos in lista_datos:
                if datos:
                    f.write(f'"{datos["archivo"]}",')
                    f.write(f'"{datos["id"]}",')
                    f.write(f'"{datos["especie"]}",')
                    f.write(f'{datos["longitud"]},')
                    f.write(f'"{datos["secuencia"][:60]}"\n')
        
        print(f"\n✓ Datos guardados en: {output_file}")
        return True
    except Exception as e:
        print(f"\nError al guardar CSV: {e}")
        return False


def guardar_datos_txt(lista_datos, output_file='datos_extraidos.txt'):
    """
    Guarda los datos extraídos en un archivo de texto
    """
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("="*70 + "\n")
            f.write("DATOS EXTRAÍDOS DE ARCHIVOS FASTA\n")
            f.write(f"Fecha de extracción: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("="*70 + "\n\n")
            
            for i, datos in enumerate(lista_datos, 1):
                if datos:
                    f.write(f"\n{'='*70}\n")
                    f.write(f"SECUENCIA {i}\n")
                    f.write(f"{'='*70}\n")
                    f.write(f"Archivo:    {datos['archivo']}\n")
                    f.write(f"ID:         {datos['id']}\n")
                    f.write(f"Especie:    {datos['especie']}\n")
                    f.write(f"Longitud:   {datos['longitud']:,} nucleótidos\n")
                    f.write(f"Encabezado: {datos['header_completo']}\n")
                    f.write(f"\nPrimeros 200 nucleótidos:\n")
                    f.write(f"{datos['secuencia'][:200]}\n")
                    f.write(f"\n{'='*70}\n")
        
        print(f"Datos guardados en: {output_file}")
        return True
    except Exception as e:
        print(f"Error al guardar TXT: {e}")
        return False


def crear_resumen_comparativo(lista_datos):
    """
    Crea un resumen comparativo entre las especies
    """
    if len(lista_datos) < 2:
        return
    
    print(f"\n{'='*70}")
    print("RESUMEN COMPARATIVO ENTRE ESPECIES")
    print(f"{'='*70}\n")
    
    # Crear tabla comparativa
    print(f"{'Característica':<30} | {'Especie 1':<20} | {'Especie 2':<20}")
    print(f"{'-'*30} | {'-'*20} | {'-'*20}")
    
    for i in range(min(2, len(lista_datos))):
        datos = lista_datos[i]
        if datos:
            if i == 0:
                especie1_id = datos['id']
                especie1_nombre = datos['especie']
                especie1_long = datos['longitud']
            else:
                especie2_id = datos['id']
                especie2_nombre = datos['especie']
                especie2_long = datos['longitud']
    
    print(f"{'ID de secuencia':<30} | {especie1_id:<20} | {especie2_id:<20}")
    print(f"{'Especie':<30} | {especie1_nombre:<20} | {especie2_nombre:<20}")
    print(f"{'Longitud (nucleótidos)':<30} | {especie1_long:>20,} | {especie2_long:>20,}")
    print(f"{'Diferencia de longitud':<30} | {abs(especie1_long - especie2_long):>41,}")
    
    print(f"\n{'='*70}")


# ==============================================================================
# FUNCIÓN PRINCIPAL
# ==============================================================================

def main():
    """
    Función principal
    """
    print("="*70)
    print("EXTRACTOR DE DATOS FASTA")
    print("Sesión 1 - Bioinformática")
    print("="*70)
    print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # Lista de archivos a procesar
    archivos = ['especie1.fasta', 'especie2.fasta']
    
    # Buscar archivos FASTA en el directorio actual
    archivos_encontrados = []
    for archivo in os.listdir('.'):
        if archivo.endswith('.fasta') or archivo.endswith('.fa'):
            archivos_encontrados.append(archivo)
    
    if archivos_encontrados:
        print(f"\nArchivos FASTA encontrados: {len(archivos_encontrados)}")
        for archivo in archivos_encontrados:
            print(f"   - {archivo}")
        archivos = archivos_encontrados
    else:
        print("\nNo se encontraron archivos .fasta en el directorio actual")
        print("Intentando buscar archivos predeterminados...")
    
    # Extraer datos de cada archivo
    lista_datos = []
    
    for archivo in archivos:
        print(f"\n[*] Procesando: {archivo}...")
        datos = extraer_datos_fasta(archivo)
        
        if datos:
            mostrar_datos_extraidos(datos)
            lista_datos.append(datos)
    
    # Crear resumen comparativo
    if len(lista_datos) >= 2:
        crear_resumen_comparativo(lista_datos)
    
    # Guardar datos extraídos
    if lista_datos:
        print(f"\n{'='*70}")
        print("GUARDANDO DATOS EXTRAÍDOS")
        print(f"{'='*70}")
        guardar_datos_csv(lista_datos)
        guardar_datos_txt(lista_datos)
    
    print(f"\n{'='*70}")
    print("✓ EXTRACCIÓN COMPLETADA")
    print(f"{'='*70}")
    print(f"\nTotal de secuencias procesadas: {len(lista_datos)}")
    print("\nArchivos generados:")
    print("  - datos_extraidos.csv (formato tabla)")
    print("  - datos_extraidos.txt (formato texto)")
    print(f"\n{'='*70}\n")


if __name__ == "__main__":
    main()