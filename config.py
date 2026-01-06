"""
Archivo de configuración central del proyecto.
Aquí se definen rutas, parámetros y configuraciones globales.
"""

from pathlib import Path

# ============================================================================
# CONFIGURACIÓN DE DIRECTORIOS
# ============================================================================

# Directorio raíz del proyecto
PROJECT_ROOT = Path(__file__).parent

# Directorios de datos
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"           # Archivos originales sin procesar
CLEANED_DATA_DIR = DATA_DIR / "cleaned"   # Archivos procesados y limpios

# Directorio de logs y reportes
LOGS_DIR = PROJECT_ROOT / "logs"
REPORTS_DIR = PROJECT_ROOT / "reports"

# Crear directorios si no existen
for directory in [RAW_DATA_DIR, CLEANED_DATA_DIR, LOGS_DIR, REPORTS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


# ============================================================================
# CONFIGURACIÓN DE LOGGING
# ============================================================================

LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            'datefmt': '%Y-%m-%d %H:%M:%S'
        },
        'detailed': {
            'format': '%(asctime)s - %(name)s - [%(levelname)s] - %(filename)s:%(lineno)d - %(message)s',
            'datefmt': '%Y-%m-%d %H:%M:%S'
        }
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'level': 'INFO',
            'formatter': 'standard',
            'stream': 'ext://sys.stdout'
        },
        'file': {
            'class': 'logging.FileHandler',
            'level': 'DEBUG',
            'formatter': 'detailed',
            'filename': str(LOGS_DIR / 'cleaning_pipeline.log'),
            'mode': 'a',
            'encoding': 'utf-8'
        }
    },
    'root': {
        'level': 'DEBUG',
        'handlers': ['console', 'file']
    }
}


# ============================================================================
# CONFIGURACIÓN DE PROCESAMIENTO
# ============================================================================

# Número de workers para procesamiento paralelo
MAX_WORKERS = 4

# Encoding por defecto para archivos CSV
DEFAULT_CSV_ENCODING = 'utf-8'

# Encodings alternativos a probar si falla el principal
FALLBACK_ENCODINGS = ['latin-1', 'iso-8859-1', 'cp1252']


# ============================================================================
# CONFIGURACIÓN DE LIMPIEZA
# ============================================================================

# Columnas estándar esperadas en el output final (puedes ajustar según necesites)
STANDARD_OUTPUT_COLUMNS = [
    'carrier',
    'tracking_number',
    'date',
    'status',
    'origin',
    'destination',
    'weight',
    'cost'
]

# Valores considerados como nulos o vacíos (además de NaN)
NULL_VALUES = ['', ' ', 'N/A', 'NA', 'null', 'NULL', 'none', 'NONE', '-', '--']


# ============================================================================
# CONFIGURACIÓN POR CARRIER (Placeholder - se llenará con cada carrier)
# ============================================================================

CARRIER_CONFIGS = {
    # Ejemplo de estructura que usaremos:
    # 'carrier_a': {
    #     'input_file': str(RAW_DATA_DIR / 'carrier_a.csv'),
    #     'cleaner_class': 'CarrierACleaner',
    #     'specific_settings': {
    #         'date_format': '%Y-%m-%d',
    #         'decimal_separator': '.',
    #     }
    # },
}


# ============================================================================
# FUNCIONES AUXILIARES
# ============================================================================

def get_raw_file_path(filename: str) -> Path:
    """
    Retorna la ruta completa de un archivo en el directorio raw.
    
    Args:
        filename: Nombre del archivo
        
    Returns:
        Path completo del archivo
    """
    return RAW_DATA_DIR / filename


def get_cleaned_file_path(filename: str) -> Path:
    """
    Retorna la ruta completa de un archivo en el directorio cleaned.
    
    Args:
        filename: Nombre del archivo
        
    Returns:
        Path completo del archivo
    """
    return CLEANED_DATA_DIR / filename