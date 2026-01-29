"""
Módulo base para limpiadores de archivos.
Contiene la clase abstracta BaseFileCleaner que debe ser heredada por todos los limpiadores específicos.
"""

from abc import ABC, abstractmethod
import pandas as pd
from pathlib import Path
from typing import Optional
import logging
from datetime import datetime
import csv


class BaseFileCleaner(ABC):
    """
    Clase base abstracta para todos los limpiadores de archivos.
    
    Attributes:
        input_path (Path): Ruta del archivo de entrada
        output_path (Path): Ruta del archivo de salida
        logger (logging.Logger): Logger específico para este limpiador
        df (pd.DataFrame): DataFrame con los datos cargados
    """
    
    def __init__(self, input_path: str, output_path: Optional[str] = None):
        """
        Inicializa el limpiador.
        
        Args:
            input_path: Ruta del archivo a limpiar
            output_path: Ruta del archivo de salida (opcional)
        """
        self.input_path = Path(input_path)
        self.output_path = Path(output_path) if output_path else self._default_output_path()
        self.logger = self._setup_logger()
        self.df = None
        self._original_rows = 0
        self._cleaned_rows = 0
    
    def _default_output_path(self) -> Path:
        """
        Genera una ruta de salida por defecto basada en el archivo de entrada.
        
        Returns:
            Path con la ruta de salida
        """
        from config import CLEANED_DATA_DIR
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return CLEANED_DATA_DIR / f"{self.input_path.stem}_cleaned_{timestamp}.csv"
    
    def _setup_logger(self) -> logging.Logger:
        """
        Configura el logger específico para esta clase limpiadora.
        
        Returns:
            Logger configurado
        """
        logger = logging.getLogger(self.__class__.__name__)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger
    
    def load_data(self) -> pd.DataFrame:
        """
        Carga el archivo según su extensión con detección automática de delimitador.
        Soporta: .csv, .xlsx, .xls
        
        Returns:
            DataFrame con los datos cargados
            
        Raises:
            ValueError: Si el formato no es soportado
            Exception: Si hay error al cargar el archivo
        """
        try:
            extension = self.input_path.suffix.lower()
            
            if extension == '.csv':
                # Detectar delimitador automáticamente
                with open(self.input_path, 'r', encoding='utf-8', errors='ignore') as f:
                    sample = ''.join([f.readline() for _ in range(5)])
                    sniffer = csv.Sniffer()
                    delimiter = sniffer.sniff(sample).delimiter
                
                self.logger.info(f"Delimitador detectado: '{delimiter}'")
                
                # Cargar CSV con el delimitador detectado
                for encoding in ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']:
                    try:
                        self.df = pd.read_csv(
                            self.input_path, 
                            encoding=encoding,
                            sep=delimiter,
                            quotechar='"',
                            doublequote=True,
                            skipinitialspace=True
                        )
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    raise ValueError("No se pudo decodificar el archivo CSV con encodings comunes")
                    
            elif extension in ['.xlsx', '.xls']:
                self.df = pd.read_excel(self.input_path)
                
            else:
                raise ValueError(f"Formato no soportado: {extension}")
            
            self._original_rows = len(self.df)
            self.logger.info(f"✓ Archivo cargado: {self.input_path.name} ({self._original_rows} filas, {len(self.df.columns)} columnas)")
            return self.df
            
        except Exception as e:
            self.logger.error(f"✗ Error cargando archivo {self.input_path.name}: {e}")
            raise
    
    @abstractmethod
    def clean(self) -> pd.DataFrame:
        """
        Método abstracto que debe implementar cada limpiador específico.
        Aquí va la lógica de limpieza personalizada para cada tipo de archivo.
        
        Returns:
            DataFrame limpio
        """
        pass
    
    def save_data(self, df: pd.DataFrame) -> None:
        """
        Guarda el DataFrame limpio como archivo CSV compatible con BigQuery.
        
        Args:
            df: DataFrame a guardar
            
        Raises:
            Exception: Si hay error al guardar el archivo
        """
        try:
            # Crear directorio de salida si no existe
            self.output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Reemplazar None/NaN con string vacío para evitar comillas vacías ""
            # BigQuery interpreta campos vacíos (sin comillas) como NULL
            df = df.fillna('')
            
            # Guardar CSV con comillas mínimas (solo donde sea necesario)
            df.to_csv(
                self.output_path, 
                index=False, 
                encoding='utf-8',
                quoting=csv.QUOTE_MINIMAL,    # Solo comillas donde sean necesarias
                quotechar='"',                # Usa comillas dobles
                sep=',',                      # Delimitador coma
                lineterminator='\n',          # Salto de línea estándar
                na_rep=''                     # Representar NA como string vacío
            )
            
            self._cleaned_rows = len(df)
            rows_removed = self._original_rows - self._cleaned_rows
            
            self.logger.info(f"✓ Archivo guardado: {self.output_path}")
            self.logger.info(f"  - Filas originales: {self._original_rows}")
            self.logger.info(f"  - Filas finales: {self._cleaned_rows}")
            self.logger.info(f"  - Filas eliminadas: {rows_removed} ({rows_removed/self._original_rows*100:.1f}%)")
            
        except Exception as e:
            self.logger.error(f"✗ Error guardando archivo: {e}")
            raise
    
    def process(self) -> Path:
        """
        Ejecuta el proceso completo de limpieza: cargar -> limpiar -> guardar.
        
        Returns:
            Path del archivo de salida generado
            
        Raises:
            Exception: Si hay error en cualquier paso del proceso
        """
        try:
            self.logger.info(f"{'='*60}")
            self.logger.info(f"Iniciando limpieza: {self.__class__.__name__}")
            self.logger.info(f"{'='*60}")
            
            # Cargar datos
            self.load_data()
            
            # Limpiar datos
            self.logger.info("Ejecutando limpieza...")
            cleaned_df = self.clean()
            
            # Validar que se retornó un DataFrame
            if not isinstance(cleaned_df, pd.DataFrame):
                raise TypeError("El método clean() debe retornar un pandas DataFrame")
            
            # Guardar datos
            self.save_data(cleaned_df)
            
            self.logger.info(f"{'='*60}")
            self.logger.info(f"✓ Limpieza completada exitosamente")
            self.logger.info(f"{'='*60}\n")
            
            return self.output_path
            
        except Exception as e:
            self.logger.error(f"{'='*60}")
            self.logger.error(f"✗ Error en el proceso de limpieza: {e}")
            self.logger.error(f"{'='*60}\n")
            raise
    
    def get_stats(self) -> dict:
        """
        Retorna estadísticas del proceso de limpieza.
        
        Returns:
            Diccionario con estadísticas
        """
        return {
            'cleaner': self.__class__.__name__,
            'input_file': str(self.input_path),
            'output_file': str(self.output_path),
            'original_rows': self._original_rows,
            'cleaned_rows': self._cleaned_rows,
            'rows_removed': self._original_rows - self._cleaned_rows,
            'removal_percentage': round((self._original_rows - self._cleaned_rows) / self._original_rows * 100, 2) if self._original_rows > 0 else 0
        }