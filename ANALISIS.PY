#!/usr/bin/env python3
"""
Analizador de archivos FASTA para Sesión 1 - Bioinformática
Analiza secuencias de CERDO (especie1) y PEZ CEBRA (especie2)
"""

def parse_fasta(filename):
    """
    Lee un archivo FASTA y extrae información relevante
    """
    with open(filename, 'r') as f:
        lines = f.readlines()
    
    # Procesar encabezado (primera línea con >)
    header = lines[0].strip()
    
    # Extraer ID y metadatos
    header_parts = header[1:].split()
    seq_id = header_parts[0]
    
    # Unir todas las líneas de secuencia
    sequence = ''.join(line.strip() for line in lines[1:] if not line.startswith('>'))
    
    return {
        'header': header,
        'id': seq_id,
        'sequence': sequence,
        'length': len(sequence)
    }


def analyze_sequence(seq_data, species_name):
    """
    Analiza composición y características de la secuencia
    """
    sequence = seq_data['sequence'].upper()
    length = seq_data['length']
    
    # Contar nucleótidos
    count_a = sequence.count('A')
    count_t = sequence.count('T')
    count_g = sequence.count('G')
    count_c = sequence.count('C')
    count_n = sequence.count('N')
    
    # Calcular porcentajes
    gc_content = ((count_g + count_c) / length) * 100 if length > 0 else 0
    at_content = ((count_a + count_t) / length) * 100 if length > 0 else 0
    
    print(f"\n{'='*60}")
    print(f"ANÁLISIS DE SECUENCIA: {species_name}")
    print(f"{'='*60}")
    print(f"\nID de la secuencia: {seq_data['id']}")
    print(f"Encabezado completo: {seq_data['header']}")
    print(f"\n--- ESTADÍSTICAS BÁSICAS ---")
    print(f"Longitud total: {length:,} nucleótidos")
    print(f"\n--- COMPOSICIÓN DE NUCLEÓTIDOS ---")
    print(f"Adenina (A):  {count_a:,} ({(count_a/length)*100:.2f}%)")
    print(f"Timina (T):   {count_t:,} ({(count_t/length)*100:.2f}%)")
    print(f"Guanina (G):  {count_g:,} ({(count_g/length)*100:.2f}%)")
    print(f"Citosina (C): {count_c:,} ({(count_c/length)*100:.2f}%)")
    if count_n > 0:
        print(f"Desconocido (N): {count_n:,} ({(count_n/length)*100:.2f}%)")
    
    print(f"\n--- CONTENIDO GC/AT ---")
    print(f"Contenido GC: {gc_content:.2f}%")
    print(f"Contenido AT: {at_content:.2f}%")
    
    # Primeros 60 nucleótidos
    print(f"\n--- INICIO DE LA SECUENCIA (primeros 60 nt) ---")
    print(sequence[:60])
    
    return {
        'species': species_name,
        'id': seq_data['id'],
        'length': length,
        'gc_content': gc_content,
        'counts': {'A': count_a, 'T': count_t, 'G': count_g, 'C': count_c, 'N': count_n}
    }


def generate_sql_inserts(analyses):
    """
    Genera comandos SQL INSERT para base de datos
    """
    print(f"\n{'='*60}")
    print("COMANDOS SQL PARA INSERCIÓN EN BASE DE DATOS")
    print(f"{'='*60}\n")
    
    # Inserts para tabla ESPECIES
    print("-- Inserts para tabla ESPECIES")
    print("INSERT INTO ESPECIES (id_especie, nombre_cientifico, nombre_comun, reino, clase, orden, familia, fecha_registro)")
    print("VALUES")
    print("  (1, 'Sus scrofa', 'Cerdo doméstico', 'Animalia', 'Mammalia', 'Artiodactyla', 'Suidae', CURRENT_DATE),")
    print("  (2, 'Danio rerio', 'Pez cebra', 'Animalia', 'Actinopterygii', 'Cypriniformes', 'Cyprinidae', CURRENT_DATE);")
    
    print("\n-- Inserts para tabla SECUENCIAS")
    for i, analysis in enumerate(analyses, 1):
        print(f"""
INSERT INTO SECUENCIAS (id_secuencia, id_especie, identificador_ncbi, tipo_secuencia, 
                        descripcion, longitud, base_datos_origen, fecha_descarga)
VALUES ({i}, {i}, '{analysis['id']}', 'DNA genomico', 
        'Secuencia de {analysis['species']}', {analysis['length']}, 
        'Ensembl', CURRENT_DATE);""")


def main():
    """
    Función principal
    """
    print("="*60)
    print("ANALIZADOR DE SECUENCIAS FASTA")
    print("Sesión 1 - Bases de datos biológicas")
    print("="*60)
    
    # Analizar archivos
    print("\n[*] Leyendo archivos FASTA...")
    
    # ESPECIE 1: CERDO
    especie1 = parse_fasta('especie1.fa')  # Sus scrofa (cerdo)
    analysis1 = analyze_sequence(especie1, "CERDO (Sus scrofa)")
    
    # ESPECIE 2: PEZ CEBRA
    especie2 = parse_fasta('especie2.fa')  # Danio rerio (pez cebra)
    analysis2 = analyze_sequence(especie2, "PEZ CEBRA (Danio rerio)")
    
    # Comparación
    print(f"\n{'='*60}")
    print("COMPARACIÓN ENTRE ESPECIES")
    print(f"{'='*60}")
    print(f"\nCerdo - Contenido GC: {analysis1['gc_content']:.2f}%")
    print(f"Pez Cebra - Contenido GC: {analysis2['gc_content']:.2f}%")
    print(f"\nDiferencia de longitud: {abs(analysis1['length'] - analysis2['length'])} nucleótidos")
    
    # Generar SQL
    generate_sql_inserts([analysis1, analysis2])
    
    print(f"\n{'='*60}")
    print("ANÁLISIS COMPLETADO")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()