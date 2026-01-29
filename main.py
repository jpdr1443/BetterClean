"""
Script principal para ejecutar el pipeline de limpieza de archivos.
"""

import argparse
import logging.config
import sys
from pathlib import Path

# Configurar encoding para Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Importar configuración
from config import (
    LOGGING_CONFIG,
    MAX_WORKERS,
    RAW_DATA_DIR,
    REPORTS_DIR
)

# Importar pipeline
from pipeline import CleaningPipeline

# Importar limpiadores
try:
    from cleaners.molina import MolinaCleaner
    print("[OK] MolinaCleaner importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando MolinaCleaner: {e}")
    sys.exit(1)

try:
    from cleaners.molinaOKMcleaner import MolinaOKMCleaner
    print("[OK] MolinaOKMCleaner importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando MolinaOKMCleaner: {e}")
    sys.exit(1)

try:
    from cleaners.cigna import CignaCleaner
    print("[OK] CignaCleaner importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando CignaCleaner: {e}")
    sys.exit(1)

try:
    from cleaners.united import UnitedCleaner
    print("[OK] UnitedCleaner importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando UnitedCleaner: {e}")
    sys.exit(1)

try:
    from cleaners.community import CommunityCleaner
    print("[OK] CommunityCleaner importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando CommunityCleaner: {e}")
    sys.exit(1)

try:
    from cleaners.aetna import AetnaCleaner
    print("[OK] AetnaCleaner importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando AetnaCleaner: {e}")
    sys.exit(1)

try:
    from cleaners.ambetter import AmbetterCleaner
    print("[OK] AmbetterCleaner importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando AmbetterCleaner: {e}")
    sys.exit(1)

try:
    from cleaners.floridablue import FloridaBlueCleaner
    print("[OK] FloridaBlueCleaner importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando FloridaBlueCleaner: {e}")
    sys.exit(1)

try:
    from cleaners.amerihealth import AmeriHealthCleaner
    print("[OK] AmeriHealthCleaner importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando AmeriHealthCleaner: {e}")
    sys.exit(1)

try:
    from cleaners.bluecross import BlueCrossCleaner
    print("[OK] BlueCrossCleaner importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando BlueCrossCleaner: {e}")
    sys.exit(1)

try:
    from cleaners.oscar import OscarCleaner
    print("[OK] Oscar importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando Oscar: {e}")
    sys.exit(1)    

try:
    from cleaners.shrepa import SherpaCleaner   
    print("[OK] SherpaCleaner importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando SherpaCleaner: {e}")
    sys.exit(1)    

try:
    from cleaners.anthem import AnthemCleaner   
    print("[OK] anthem importado correctamente")
except ImportError as e:
    print(f"[ERROR] Error importando anthem: {e}")
    sys.exit(1)    

def setup_logging():
    """Configura el sistema de logging."""
    try:
        logging.config.dictConfig(LOGGING_CONFIG)
    except Exception as e:
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        logging.warning(f"Usando configuración de logging básica. Error: {e}")


def parse_arguments():
    """
    Parsea los argumentos de línea de comandos.
    
    Returns:
        Namespace con los argumentos parseados
    """
    parser = argparse.ArgumentParser(
        description='Pipeline de limpieza de archivos de carriers'
    )
    
    parser.add_argument(
        '--sequential',
        action='store_true',
        help='Ejecutar limpieza de forma secuencial en lugar de paralela'
    )
    
    parser.add_argument(
        '--workers',
        type=int,
        default=MAX_WORKERS,
        help=f'Número de workers para procesamiento paralelo (default: {MAX_WORKERS})'
    )
    
    parser.add_argument(
        '--save-report',
        action='store_true',
        help='Guardar reporte detallado en JSON'
    )
    
    parser.add_argument(
        '--manual',
        action='store_true',
        help='Usar configuración manual en lugar de detección automática'
    )
    
    return parser.parse_args()


def detect_cleaner_by_filename(filename: str):
    """
    Detecta qué limpiador usar basándose en el nombre del archivo.
    
    Args:
        filename: Nombre del archivo
        
    Returns:
        Clase del limpiador correspondiente o None
    """
    filename_lower = filename.lower()
    
    # Mapeo de palabras clave a limpiadores
    if 'molina' in filename_lower:
        # Diferenciar entre OKM y otros tipos de Molina
        if '_okm' in filename_lower:
            return MolinaOKMCleaner  # Usa QUOTE_ALL
        else:
            return MolinaCleaner     # Usa QUOTE_MINIMAL (mpt, dgm, etc.)
    elif 'cigna' in filename_lower:
        return CignaCleaner
    elif 'united' in filename_lower:
        return UnitedCleaner
    elif 'community' in filename_lower:
        return CommunityCleaner
    elif 'aetna' in filename_lower:
        return AetnaCleaner
    elif 'ambetter' in filename_lower:
        return AmbetterCleaner
    elif 'floridablue' in filename_lower:
        return FloridaBlueCleaner
    elif 'amerihealth' in filename_lower:
        return AmeriHealthCleaner
    elif 'bluecross' in filename_lower:
        return BlueCrossCleaner
    elif 'oscar' in filename_lower:
        return OscarCleaner    
    elif 'sherpa' in filename_lower:
        return SherpaCleaner    
    elif 'anthem' in filename_lower:
        return AnthemCleaner
    return None


def group_bluecross_files(files):
    """
    Agrupa archivos BlueCross por fecha para procesarlos juntos.
    
    Args:
        files: Lista de archivos Path
        
    Returns:
        Diccionario con grupos: {fecha: [archivo1, archivo2, archivo3]}
    """
    import re
    
    bluecross_groups = {}
    
    for file in files:
        if 'bluecross' in file.name.lower():
            # Extraer fecha del nombre (buscar patrón YYYY-MM-DD o similar)
            match = re.search(r'(\d{4}-\d{2}-\d{2})', file.name)
            if match:
                date_key = match.group(1)
            else:
                # Si no hay fecha, usar "default" como clave
                date_key = "default"
            
            if date_key not in bluecross_groups:
                bluecross_groups[date_key] = []
            
            bluecross_groups[date_key].append(file)
    
    return bluecross_groups


def build_config_manual():
    """
    Construye la configuración del pipeline manualmente.
    
    Returns:
        Diccionario con la configuración {ruta_archivo: ClaseLimpiadora}
    """
    config = {
        # Configuración manual de archivos
        str(RAW_DATA_DIR / 'molina_2025-11-15_dgm.csv'): MolinaCleaner,
    }
    
    return config


def build_config_auto():
    """
    Construye la configuración automáticamente detectando archivos en data/raw/.
    AGRUPA archivos BlueCross para procesarlos juntos.
    
    Returns:
        Diccionario con la configuración {ruta_archivo: ClaseLimpiadora}
    """
    print("\n" + "="*60)
    print("DETECCION AUTOMATICA DE ARCHIVOS")
    print("="*60)
    
    config = {}
    
    # Buscar todos los archivos CSV y Excel en data/raw/
    raw_files = list(RAW_DATA_DIR.glob('*.csv')) + \
                list(RAW_DATA_DIR.glob('*.xlsx')) + \
                list(RAW_DATA_DIR.glob('*.xls'))
    
    print(f"\nArchivos encontrados en {RAW_DATA_DIR}: {len(raw_files)}")
    
    # ========================================================================
    # PASO 1: Agrupar archivos BlueCross
    # ========================================================================
    bluecross_groups = group_bluecross_files(raw_files)
    bluecross_files_processed = set()
    
    if bluecross_groups:
        print(f"\n[INFO] Detectados {len(bluecross_groups)} grupo(s) de BlueCross")
        
        for date_key, group_files in bluecross_groups.items():
            print(f"\n  [GROUP] BlueCross - Fecha: {date_key}")
            print(f"          Archivos en grupo: {len(group_files)}")
            for f in group_files:
                print(f"            - {f.name}")
                bluecross_files_processed.add(f)
            
            # Usar el PRIMER archivo del grupo (puede ser cualquiera)
            representative_file = sorted(group_files)[0]
            config[str(representative_file)] = BlueCrossCleaner
            print(f"          [OK] Usando: {representative_file.name}")
            print(f"               Limpiador: BlueCrossCleaner")
            print(f"               (Unificará todos los archivos del grupo)")
    
    # ========================================================================
    # PASO 2: Procesar archivos normales (NO BlueCross)
    # ========================================================================
    print(f"\n[INFO] Procesando archivos individuales...")
    
    for file_path in raw_files:
        # Saltar archivos BlueCross (ya fueron agrupados)
        if file_path in bluecross_files_processed:
            continue
        
        print(f"\n  [FILE] {file_path.name}")
        cleaner_class = detect_cleaner_by_filename(file_path.name)
        
        if cleaner_class:
            config[str(file_path)] = cleaner_class
            print(f"     [OK] Limpiador asignado: {cleaner_class.__name__}")
        else:
            print(f"     [SKIP] No se encontró limpiador para este archivo")
    
    print("\n" + "="*60 + "\n")
    
    return config


def validate_input_files(config: dict) -> bool:
    """
    Valida que todos los archivos de entrada existan.
    
    Args:
        config: Configuración del pipeline
        
    Returns:
        True si todos los archivos existen, False si falta alguno
    """
    missing_files = []
    
    for file_path in config.keys():
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        logger = logging.getLogger('main')
        logger.error("Los siguientes archivos no fueron encontrados:")
        for file in missing_files:
            logger.error(f"  [X] {file}")
        return False
    
    return True


def main():
    """Función principal que ejecuta el pipeline."""
    
    print("\n" + "="*60)
    print("PIPELINE DE LIMPIEZA DE ARCHIVOS - INICIANDO")
    print("="*60 + "\n")
    
    # Configurar logging
    setup_logging()
    logger = logging.getLogger('main')
    
    # Parsear argumentos
    args = parse_arguments()
    
    # Construir configuración
    if args.manual:
        print("Modo: CONFIGURACION MANUAL")
        config = build_config_manual()
    else:
        print("Modo: DETECCION AUTOMATICA")
        config = build_config_auto()
    
    if not config:
        print("\n" + "="*60)
        print("[ERROR] No hay archivos configurados para procesar")
        print("="*60)
        print("\nOpciones:")
        print("1. Asegurate de tener archivos en data/raw/")
        print("2. Los archivos deben tener el nombre del carrier (ej: molina_*.csv, cigna_*.xlsx)")
        print("\n3. Si quieres usar configuracion manual:")
        print("   python main.py --manual")
        return 1
    
    print(f"\n[INFO] Total de tareas a procesar: {len(config)}")
    for path, cleaner in config.items():
        print(f"   - {Path(path).name} -> {cleaner.__name__}")
    
    # Validar que los archivos existen
    print("\n[INFO] Validando archivos de entrada...")
    if not validate_input_files(config):
        print("\n[ERROR] Proceso abortado: archivos faltantes")
        return 1
    
    print("[OK] Todos los archivos de entrada encontrados\n")
    
    # Crear pipeline
    pipeline = CleaningPipeline(config)
    
    # Ejecutar pipeline
    try:
        if args.sequential:
            logger.info("Modo de ejecucion: SECUENCIAL")
            results = pipeline.run_sequential()
        else:
            logger.info(f"Modo de ejecucion: PARALELO ({args.workers} workers)")
            results = pipeline.run_parallel(max_workers=args.workers)
        
        # Guardar reporte si se solicitó
        if args.save_report:
            report_path = REPORTS_DIR / f"cleaning_report_{pipeline.start_time.strftime('%Y%m%d_%H%M%S')}.json"
            pipeline.save_report(str(report_path))
        
        # Verificar si hubo errores
        failed_files = pipeline.get_failed_files()
        if failed_files:
            logger.warning(f"\n[WARNING] {len(failed_files)} archivo(s) fallaron en el proceso")
            logger.warning("Revisa los logs para mas detalles")
            return 1
        else:
            logger.info("\n[SUCCESS] Todos los archivos fueron procesados exitosamente")
            return 0
            
    except KeyboardInterrupt:
        logger.warning("\n[WARNING] Proceso interrumpido por el usuario")
        return 130
    except Exception as e:
        logger.error(f"\n[ERROR] Error critico en el pipeline: {e}", exc_info=True)
        print("\n" + "="*60)
        print("ERROR DETALLADO:")
        print("="*60)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except Exception as e:
        print(f"\n[ERROR] Error fatal: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)