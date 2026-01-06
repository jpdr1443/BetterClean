"""
Módulo pipeline para orquestar el proceso de limpieza de múltiples archivos.
"""

import logging
from typing import Dict, Type, List
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import json


class CleaningPipeline:
    """
    Orquestador del proceso de limpieza de múltiples archivos.
    Permite ejecución secuencial o paralela de los limpiadores.
    
    Attributes:
        config (Dict): Configuración con archivos y sus limpiadores
        logger (logging.Logger): Logger del pipeline
        results (Dict): Resultados de la ejecución
    """
    
    def __init__(self, config: Dict[str, Type]):
        """
        Inicializa el pipeline de limpieza.
        
        Args:
            config: Diccionario con rutas de archivos como keys y clases limpiadoras como values
                   Ejemplo: {'path/to/file.csv': CarrierACleaner}
        """
        self.config = config
        self.logger = self._setup_logger()
        self.results = {}
        self.start_time = None
        self.end_time = None
    
    def _setup_logger(self) -> logging.Logger:
        """
        Configura el logger del pipeline.
        
        Returns:
            Logger configurado
        """
        logger = logging.getLogger('CleaningPipeline')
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
    
    def _process_single_file(self, input_path: str, cleaner_class: Type) -> Dict:
        """
        Procesa un solo archivo con su limpiador correspondiente.
        
        Args:
            input_path: Ruta del archivo a procesar
            cleaner_class: Clase limpiadora a utilizar
            
        Returns:
            Diccionario con el resultado del proceso
        """
        try:
            cleaner = cleaner_class(input_path)
            output_path = cleaner.process()
            stats = cleaner.get_stats()
            
            return {
                'status': 'success',
                'output': str(output_path),
                'stats': stats
            }
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'error_type': type(e).__name__
            }
    
    def run_sequential(self) -> Dict:
        """
        Ejecuta la limpieza de archivos de forma secuencial.
        Útil para debugging o cuando los archivos son muy grandes.
        
        Returns:
            Diccionario con los resultados de todos los procesos
        """
        self.start_time = datetime.now()
        self.logger.info("\n" + "="*80)
        self.logger.info("INICIANDO PIPELINE DE LIMPIEZA (MODO SECUENCIAL)")
        self.logger.info(f"Total de archivos a procesar: {len(self.config)}")
        self.logger.info("="*80 + "\n")
        
        for idx, (input_path, cleaner_class) in enumerate(self.config.items(), 1):
            self.logger.info(f"[{idx}/{len(self.config)}] Procesando: {Path(input_path).name}")
            result = self._process_single_file(input_path, cleaner_class)
            self.results[input_path] = result
            
            if result['status'] == 'error':
                self.logger.error(f"✗ Error: {result['error']}")
        
        self.end_time = datetime.now()
        self._print_summary()
        
        return self.results
    
    def run_parallel(self, max_workers: int = 4) -> Dict:
        """
        Ejecuta la limpieza de archivos en paralelo.
        Más rápido pero usa más recursos.
        
        Args:
            max_workers: Número máximo de workers paralelos
            
        Returns:
            Diccionario con los resultados de todos los procesos
        """
        self.start_time = datetime.now()
        self.logger.info("\n" + "="*80)
        self.logger.info("INICIANDO PIPELINE DE LIMPIEZA (MODO PARALELO)")
        self.logger.info(f"Total de archivos a procesar: {len(self.config)}")
        self.logger.info(f"Workers paralelos: {max_workers}")
        self.logger.info("="*80 + "\n")
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Crear futures para cada archivo
            future_to_path = {
                executor.submit(self._process_single_file, path, cleaner_class): path
                for path, cleaner_class in self.config.items()
            }
            
            # Procesar resultados a medida que se completan
            completed = 0
            for future in as_completed(future_to_path):
                path = future_to_path[future]
                completed += 1
                
                self.logger.info(f"[{completed}/{len(self.config)}] Completado: {Path(path).name}")
                
                try:
                    result = future.result()
                    self.results[path] = result
                    
                    if result['status'] == 'error':
                        self.logger.error(f"✗ Error: {result['error']}")
                        
                except Exception as e:
                    self.logger.error(f"✗ Error inesperado procesando {path}: {e}")
                    self.results[path] = {
                        'status': 'error',
                        'error': str(e),
                        'error_type': type(e).__name__
                    }
        
        self.end_time = datetime.now()
        self._print_summary()
        
        return self.results
    
    def _print_summary(self) -> None:
        """Imprime un resumen de los resultados del pipeline."""
        success_count = sum(1 for r in self.results.values() if r['status'] == 'success')
        error_count = len(self.results) - success_count
        
        duration = (self.end_time - self.start_time).total_seconds()
        
        self.logger.info("\n" + "="*80)
        self.logger.info("RESUMEN DE LIMPIEZA")
        self.logger.info("="*80)
        self.logger.info(f"Total de archivos: {len(self.results)}")
        self.logger.info(f"✓ Exitosos: {success_count}")
        self.logger.info(f"✗ Con errores: {error_count}")
        self.logger.info(f"Tiempo total: {duration:.2f} segundos")
        self.logger.info("="*80)
        
        # Detalles de archivos exitosos
        if success_count > 0:
            self.logger.info("\nArchivos procesados exitosamente:")
            for path, result in self.results.items():
                if result['status'] == 'success':
                    stats = result['stats']
                    self.logger.info(f"  ✓ {Path(path).name}")
                    self.logger.info(f"    → {stats['cleaned_rows']}/{stats['original_rows']} filas ({stats['removal_percentage']}% removido)")
        
        # Detalles de errores
        if error_count > 0:
            self.logger.info("\nArchivos con errores:")
            for path, result in self.results.items():
                if result['status'] == 'error':
                    self.logger.info(f"  ✗ {Path(path).name}")
                    self.logger.info(f"    → {result['error_type']}: {result['error']}")
        
        self.logger.info("="*80 + "\n")
    
    def save_report(self, output_path: str = "cleaning_report.json") -> None:
        """
        Guarda un reporte detallado en formato JSON.
        
        Args:
            output_path: Ruta donde guardar el reporte
        """
        report = {
            'execution_date': self.start_time.isoformat() if self.start_time else None,
            'duration_seconds': (self.end_time - self.start_time).total_seconds() if self.start_time and self.end_time else None,
            'total_files': len(self.results),
            'successful': sum(1 for r in self.results.values() if r['status'] == 'success'),
            'failed': sum(1 for r in self.results.values() if r['status'] == 'error'),
            'results': self.results
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Reporte guardado en: {output_path}")
    
    def get_failed_files(self) -> List[str]:
        """
        Retorna lista de archivos que fallaron en el proceso.
        
        Returns:
            Lista con las rutas de los archivos que fallaron
        """
        return [path for path, result in self.results.items() if result['status'] == 'error']