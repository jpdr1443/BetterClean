"""
Limpiador específico para archivos del carrier BlueCross.
"""

import pandas as pd
from pathlib import Path
from cleaners.base import BaseFileCleaner
from typing import List, Optional


class BlueCrossCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier BlueCross.
    
    Funcionalidad:
    - Unifica archivos de múltiples estados (IL, OK, TX) en uno solo
    - Verifica que todas las columnas requeridas estén presentes
    - Agrega columnas faltantes con valores None
    - Elimina columnas extras no especificadas
    - Ordena columnas según el orden requerido
    """
    
    # Orden exacto de columnas requeridas
    COLUMN_ORDER = [
        'Last Name',
        'First Name',
        'Date of Birth',
        'Record Type',
        'E-App Number',
        'Exchange ID',
        'Client App ID',
        'Member Count',
        'Group Number',
        'Account Number',
        'Status',
        'Product Type',
        'Plan Name',
        'Source',
        'APTC',
        'Renewal Indicator',
        'Coverage Effective Date',
        'Paid To Date',
        'Termed',
        'Producer Name',
        'Nine Digit Producer Number',
        'Client Address 1',
        'Client Address 2',
        'City',
        'State',
        'Zip Code',
        "Client's Primary Phone",
        'Email'
    ]
    
    # Códigos de estados que se deben buscar
    STATE_CODES = ['il', 'ok', 'tx']
    
    def __init__(self, input_path: str, output_path: Optional[str] = None):
        """
        Inicializa el limpiador de BlueCross.
        
        Args:
            input_path: Ruta de uno de los archivos de estado
            output_path: Ruta del archivo de salida (opcional)
        """
        super().__init__(input_path, output_path)
        self.state_files = []
    
    def load_data(self) -> pd.DataFrame:
        """
        Carga y unifica los 3 archivos de estados (IL, OK, TX).
        """
        try:
            input_path = Path(self.input_path)
            
            if not input_path.exists():
                raise ValueError(f"El archivo no existe: {input_path}")
            
            self.logger.info(f"Archivo base: {input_path.name}")
            self.logger.info(f"Directorio: {input_path.parent}")
            directory = input_path.parent
            
            # Buscar archivos relacionados
            self.state_files = self._find_related_files(directory, input_path.name)
            
            if not self.state_files:
                raise ValueError("No se encontraron archivos BlueCross para procesar")
            
            self.logger.info(f"\nArchivos a unificar: {len(self.state_files)}")
            for idx, f in enumerate(self.state_files, 1):
                self.logger.info(f"  {idx}. {f.name}")
            
            # Unificar todos los archivos
            self.df = self._unify_files()
            
            self._original_rows = len(self.df)
            self.logger.info(f"\n✓ Archivos unificados: {self._original_rows} filas totales, {len(self.df.columns)} columnas")
            return self.df
            
        except Exception as e:
            self.logger.error(f"✗ Error cargando archivos BlueCross: {e}")
            raise
    
    def _find_related_files(self, directory: Path, base_filename: str) -> List[Path]:
        """
        Encuentra todos los archivos relacionados (IL, OK, TX).
        """
        found_files = []
        
        self.logger.info(f"\n{'='*60}")
        self.logger.info("BUSCANDO ARCHIVOS RELACIONADOS")
        self.logger.info(f"{'='*60}")
        self.logger.info(f"Archivo base: {base_filename}")
        self.logger.info(f"Directorio: {directory}")
        
        # Detectar el estado actual
        current_state = None
        filename_lower = base_filename.lower()
        
        self.logger.info(f"\nDetectando estado en el nombre del archivo...")
        for state in self.STATE_CODES:
            pattern = f'_{state}_'
            if pattern in filename_lower:
                current_state = state
                self.logger.info(f"  ✓ Estado detectado: {state.upper()} (patrón: '{pattern}')")
                break
        
        if not current_state:
            self.logger.error(f"\nERROR: No se pudo detectar estado")
            file_path = directory / base_filename
            if file_path.exists():
                return [file_path]
            return []
        
        # Buscar archivos para cada estado
        self.logger.info(f"\nBuscando archivos para todos los estados...")
        
        for state in self.STATE_CODES:
            # Crear nombre del archivo reemplazando el estado
            state_filename = filename_lower.replace(f'_{current_state}_', f'_{state}_')
            state_file = directory / state_filename
            
            self.logger.info(f"\n  Estado: {state.upper()}")
            self.logger.info(f"    Archivo: {state_filename}")
            self.logger.info(f"    Existe: {state_file.exists()}")
            
            if state_file.exists():
                found_files.append(state_file)
                self.logger.info(f"    ✓ ENCONTRADO")
            else:
                self.logger.warning(f"    ✗ NO ENCONTRADO")
        
        self.logger.info(f"\n{'='*60}")
        self.logger.info(f"Total encontrados: {len(found_files)}")
        for f in found_files:
            self.logger.info(f"  - {f.name}")
        self.logger.info(f"{'='*60}")
        
        return sorted(found_files)
    
    def _unify_files(self) -> pd.DataFrame:
        """
        Unifica los archivos en un solo DataFrame.
        """
        self.logger.info("\n" + "="*60)
        self.logger.info("UNIFICANDO ARCHIVOS DE ESTADOS")
        self.logger.info("="*60)
        
        all_dataframes = []
        
        for idx, file_path in enumerate(self.state_files):
            self.logger.info(f"\nProcesando archivo {idx + 1}/{len(self.state_files)}: {file_path.name}")
            
            # Leer el archivo
            extension = file_path.suffix.lower()
            
            if extension == '.csv':
                # Intentar diferentes encodings
                temp_df = None
                for encoding in ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']:
                    try:
                        temp_df = pd.read_csv(file_path, encoding=encoding)
                        self.logger.info(f"  - Encoding usado: {encoding}")
                        break
                    except UnicodeDecodeError:
                        continue
                
                if temp_df is None:
                    raise ValueError(f"No se pudo decodificar {file_path.name}")
                    
            elif extension in ['.xlsx', '.xls']:
                temp_df = pd.read_excel(file_path)
                self.logger.info(f"  - Archivo Excel cargado")
            else:
                self.logger.warning(f"  - Formato no soportado, omitiendo archivo")
                continue
            
            # Limpiar nombres de columnas
            temp_df.columns = temp_df.columns.str.strip()
            
            self.logger.info(f"  - Filas leídas: {len(temp_df)}")
            self.logger.info(f"  - Columnas: {len(temp_df.columns)}")
            
            all_dataframes.append(temp_df)
        
        # Concatenar todos los DataFrames
        if not all_dataframes:
            raise ValueError("No se pudo cargar ningún archivo")
        
        self.logger.info(f"\n{'='*60}")
        self.logger.info("Concatenando datos de todos los archivos...")
        
        unified_df = pd.concat(all_dataframes, ignore_index=True)
        
        self.logger.info(f"✓ Unificación completada")
        self.logger.info(f"  - Total de filas: {len(unified_df)}")
        self.logger.info(f"  - Desglose:")
        for idx, df in enumerate(all_dataframes):
            state = self.STATE_CODES[idx % len(self.STATE_CODES)].upper()
            self.logger.info(f"    {state}: {len(df)} filas")
        
        return unified_df
    
    def clean(self) -> pd.DataFrame:
        """
        Ejecuta el proceso de limpieza: verifica, agrega y ordena columnas.
        """
        df = self.df.copy()
        
        self.logger.info("\n" + "=" * 60)
        self.logger.info("INICIANDO LIMPIEZA DE ARCHIVO BLUECROSS")
        self.logger.info("=" * 60)
        
        # Limpiar nombres de columnas (eliminar espacios)
        df.columns = df.columns.str.strip()
        
        # Identificar columnas actuales
        current_columns = set(df.columns)
        required_columns = set(self.COLUMN_ORDER)
        
        self.logger.info(f"\nColumnas actuales: {len(current_columns)}")
        self.logger.info(f"Columnas requeridas: {len(required_columns)}")
        
        # ====================================================================
        # 1. IDENTIFICAR COLUMNAS FALTANTES Y AGREGARLAS
        # ====================================================================
        missing_columns = required_columns - current_columns
        if missing_columns:
            self.logger.warning(f"\nColumnas FALTANTES (se agregarán con valores None): {len(missing_columns)}")
            for col in sorted(missing_columns):
                self.logger.warning(f"  - {col}")
                df[col] = None
            self.logger.info(f"✓ {len(missing_columns)} columnas agregadas")
        else:
            self.logger.info("\n✓ Todas las columnas requeridas están presentes")
        
        # ====================================================================
        # 2. IDENTIFICAR Y ELIMINAR COLUMNAS EXTRAS
        # ====================================================================
        extra_columns = current_columns - required_columns
        if extra_columns:
            self.logger.warning(f"\nColumnas EXTRAS (se eliminarán): {len(extra_columns)}")
            for col in sorted(extra_columns):
                self.logger.warning(f"  - {col}")
            df = df.drop(columns=list(extra_columns))
            self.logger.info(f"✓ {len(extra_columns)} columnas eliminadas")
        else:
            self.logger.info("\n✓ No hay columnas extras")
        
        # ====================================================================
        # 3. ORDENAR COLUMNAS SEGÚN ESPECIFICACIÓN
        # ====================================================================
        self.logger.info("\nReordenando columnas según especificación...")
        df = df[self.COLUMN_ORDER]
        self.logger.info(f"✓ {len(self.COLUMN_ORDER)} columnas ordenadas correctamente")
        
        # ====================================================================
        # RESUMEN FINAL
        # ====================================================================
        self.logger.info("\n" + "=" * 60)
        self.logger.info("LIMPIEZA COMPLETADA")
        self.logger.info(f"Archivos unificados: {len(self.state_files)}")
        self.logger.info(f"Filas totales: {len(df)}")
        self.logger.info(f"Columnas totales: {len(df.columns)}")
        self.logger.info("=" * 60)
        
        return df