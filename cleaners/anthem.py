"""
Limpiador específico para archivos del carrier Anthem.
"""

import pandas as pd
import csv
import io
from cleaners.base import BaseFileCleaner
from typing import List


class AnthemCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier Anthem.
    
    Características:
    - Maneja archivos con encoding UTF-16LE (con BOM)
    - Detecta y elimina líneas de encabezado con fecha (ej: "List of clients as of...")
    - Convierte delimitador de tabulador a coma
    - Elimina columnas extra que no están en BigQuery
    - Convierte fechas al formato MM/DD/YYYY
    - Limpia valores con espacios extras
    - Reemplaza valores '-' con vacío
    - Exactamente 27 columnas en orden específico para BigQuery
    """
    
    # Orden exacto de columnas según BigQuery (27 columnas)
    COLUMN_ORDER = [
        'Client Name',
        'Client ID',
        'Market',
        'Status',
        'State',
        'Exchange',
        'Effective Date',
        'Original Effective Date',
        'Cancellation Date',
        'Product',
        'Plan Name',
        'New Business',
        'Bill Status',
        'Bill Due Date',
        'Renewal Month',
        'ACA',
        'Family ID',
        'Group Size',
        'Writing Agent',
        'Writing TIN',
        'Paid Agent',
        'Paid TIN',
        'Parent Agent',
        'Parent TIN',
        'Reporting Agent',
        'Reporting TIN',
        'Funding Type'
    ]
    
    # Columnas con formato fecha
    DATE_COLUMNS = [
        'Effective Date',
        'Original Effective Date',
        'Cancellation Date',
        'Bill Due Date'
    ]
    
    # Columnas que deben quedar en Title Case (formato original del carrier)
    TITLECASE_COLUMNS = [
        'Market',
        'Status',
        'Exchange',
        'Product',
        'Bill Status'
    ]
    
    # Columnas que deben quedar en MAYÚSCULAS
    UPPERCASE_COLUMNS = [
        'State',
        'New Business',
        'ACA'
    ]
    
    # Columnas que representan valores vacíos con '-'
    DASH_AS_EMPTY_COLUMNS = [
        'Family ID',
        'Group Size',
        'Reporting Agent',
        'Reporting TIN',
        'Funding Type'
    ]
    
    def load_data(self) -> pd.DataFrame:
        """
        Sobrescribe el método load_data para manejar archivos UTF-16 y TSV.
        También detecta y salta líneas de encabezado con fecha.
        """
        try:
            extension = self.input_path.suffix.lower()
            
            if extension == '.csv':
                # Detectar el encoding del archivo
                with open(self.input_path, 'rb') as f:
                    raw_data = f.read(4)
                    
                # Detectar si es UTF-16 LE con BOM
                if raw_data[:2] == b'\xff\xfe':
                    self.logger.info("Detectado encoding UTF-16 LE con BOM")
                    encoding = 'utf-16-le'
                elif raw_data[:2] == b'\xfe\xff':
                    self.logger.info("Detectado encoding UTF-16 BE con BOM")
                    encoding = 'utf-16-be'
                else:
                    encoding = 'utf-8'
                    self.logger.info("Usando encoding UTF-8")
                
                # Leer el archivo completo
                with open(self.input_path, 'rb') as f:
                    content = f.read()
                
                # Decodificar según el encoding detectado
                if encoding in ['utf-16-le', 'utf-16-be']:
                    text_content = content.decode(encoding)
                    # Eliminar BOM si existe
                    if text_content.startswith('\ufeff'):
                        text_content = text_content[1:]
                else:
                    for enc in ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']:
                        try:
                            text_content = content.decode(enc)
                            break
                        except UnicodeDecodeError:
                            continue
                    else:
                        raise ValueError("No se pudo decodificar el archivo")
                
                # Detectar el delimitador (tabulador o coma)
                first_lines = text_content.split('\n')[:3]
                sample = '\n'.join(first_lines)
                
                if '\t' in sample:
                    delimiter = '\t'
                    self.logger.info("Detectado delimitador: tabulador (TSV)")
                else:
                    delimiter = ','
                    self.logger.info("Detectado delimitador: coma (CSV)")
                
                # Detectar si la primera línea es un encabezado de fecha
                skip_rows = 0
                first_line = first_lines[0].strip() if first_lines else ''
                
                if first_line.lower().startswith('list of clients as of'):
                    skip_rows = 1
                    self.logger.info(f"Detectada línea de encabezado con fecha: '{first_line[:50]}...'")
                    self.logger.info("Esta línea será omitida")
                
                # Crear StringIO para pandas
                text_io = io.StringIO(text_content)
                
                # Leer el DataFrame
                self.df = pd.read_csv(
                    text_io,
                    sep=delimiter,
                    skiprows=skip_rows,
                    encoding='utf-8',  # Ya está decodificado
                    quotechar='"',
                    doublequote=True,
                    skipinitialspace=True,
                    on_bad_lines='skip'
                )
                
            elif extension in ['.xlsx', '.xls']:
                self.df = pd.read_excel(self.input_path)
                
            else:
                raise ValueError(f"Formato no soportado: {extension}")
            
            # Eliminar columnas vacías (como 'Unnamed: XX')
            unnamed_cols = [col for col in self.df.columns if col.startswith('Unnamed:')]
            if unnamed_cols:
                self.logger.info(f"Eliminando columnas sin nombre: {unnamed_cols}")
                self.df = self.df.drop(columns=unnamed_cols)
            
            self._original_rows = len(self.df)
            self.logger.info(f"✓ Archivo cargado: {self.input_path.name} ({self._original_rows} filas, {len(self.df.columns)} columnas)")
            
            return self.df
            
        except Exception as e:
            self.logger.error(f"✗ Error cargando archivo {self.input_path.name}: {e}")
            raise
    
    def clean(self) -> pd.DataFrame:
        """
        Ejecuta el proceso de limpieza específico para Anthem.
        
        Returns:
            DataFrame limpio y estandarizado con exactamente 27 columnas
        """
        df = self.df.copy()
        
        self.logger.info("Iniciando limpieza de archivo Anthem...")
        
        # ====================================================================
        # 1. NORMALIZAR NOMBRES DE COLUMNAS Y ESTRUCTURA
        # ====================================================================
        df = self._normalize_column_names(df)
        
        # ====================================================================
        # 2. LIMPIAR VALORES '-' (representan vacío en Anthem)
        # ====================================================================
        df = self._clean_dash_values(df)
        
        # ====================================================================
        # 3. LIMPIAR ESPACIOS EXTRAS EN TODAS LAS COLUMNAS
        # ====================================================================
        df = self._clean_whitespace(df)
        
        # ====================================================================
        # 4. LIMPIEZA DE COLUMNAS DE FECHA (formato MM/DD/YYYY)
        # ====================================================================
        df = self._clean_date_columns(df)
        
        # ====================================================================
        # 5. ESTANDARIZAR MAYÚSCULAS/MINÚSCULAS
        # ====================================================================
        df = self._standardize_case(df)
        
        # ====================================================================
        # 6. LIMPIAR INFORMACIÓN DEL CLIENTE
        # ====================================================================
        df = self._clean_client_info(df)
        
        # ====================================================================
        # 7. LIMPIAR INFORMACIÓN DE AGENTES
        # ====================================================================
        df = self._clean_agent_info(df)
        
        # ====================================================================
        # 8. VALIDACIONES DE INTEGRIDAD
        # ====================================================================
        df = self._validate_data_integrity(df)
        
        # ====================================================================
        # 9. RELLENAR CAMPOS VACÍOS CON '-' (formato BigQuery)
        # ====================================================================
        df = self._fill_empty_with_dash(df)
        
        # ====================================================================
        # 10. ORDENAR COLUMNAS EXACTAMENTE SEGÚN ESPECIFICACIÓN
        # ====================================================================
        df = self._reorder_columns(df)
        
        self.logger.info(f"Limpieza de Anthem completada. Filas finales: {len(df)}")
        
        return df
    
    def _normalize_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normaliza columnas: elimina espacios, elimina extra, agrega faltantes.
        """
        self.logger.info("Normalizando nombres de columnas...")
        
        # Eliminar espacios al inicio y final de los nombres de columnas
        df.columns = df.columns.str.strip()
        
        # Mostrar columnas actuales
        self.logger.info(f"Columnas actuales ({len(df.columns)}): {list(df.columns)}")
        
        # Identificar columnas faltantes y agregarlas
        missing_columns = set(self.COLUMN_ORDER) - set(df.columns)
        if missing_columns:
            self.logger.warning(f"Columnas faltantes (se agregaran con valores vacíos): {missing_columns}")
            for col in missing_columns:
                df[col] = None
            self.logger.info(f"  - {len(missing_columns)} columnas agregadas")
        
        # Identificar y eliminar columnas extra
        extra_columns = set(df.columns) - set(self.COLUMN_ORDER)
        if extra_columns:
            self.logger.info(f"Columnas adicionales encontradas (seran eliminadas): {extra_columns}")
            df = df.drop(columns=list(extra_columns))
            self.logger.info(f"  - {len(extra_columns)} columnas eliminadas")
        
        return df
    
    def _clean_dash_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Reemplaza valores '-' con vacío (representan NULL en Anthem).
        """
        self.logger.info("Limpiando valores '-' (representan vacío)...")
        
        # Aplicar a todas las columnas
        for col in df.columns:
            if df[col].dtype == 'object':
                # Reemplazar '-' solo cuando es el único contenido de la celda
                df[col] = df[col].apply(
                    lambda x: None if pd.notna(x) and str(x).strip() == '-' else x
                )
        
        return df
    
    def _clean_whitespace(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Elimina espacios extras al inicio y final de todos los valores de texto.
        """
        self.logger.info("Eliminando espacios extras...")
        
        for col in df.columns:
            if df[col].dtype == 'object':
                df[col] = df[col].apply(
                    lambda x: str(x).strip() if pd.notna(x) else x
                )
                # Reemplazar strings vacíos con None
                df[col] = df[col].replace(['', ' '], None)
        
        return df
    
    def _clean_date_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia y estandariza todas las columnas de fecha.
        Convierte varios formatos a YYYY-MM-DD (formato ISO para BigQuery).
        """
        self.logger.info("Limpiando columnas de fecha...")
        
        for col in self.DATE_COLUMNS:
            if col not in df.columns:
                self.logger.warning(f"Columna de fecha '{col}' no encontrada")
                continue
            
            initial_valid = df[col].notna().sum()
            
            # Intentar convertir a datetime
            # Anthem puede enviar fechas en formatos: M/D/YYYY, YYYY-MM-DD, etc.
            df[col] = pd.to_datetime(df[col], errors='coerce', format='mixed')
            
            # Convertir al formato YYYY-MM-DD (ISO, compatible con BigQuery)
            df[col] = df[col].apply(
                lambda x: x.strftime('%Y-%m-%d') if pd.notna(x) else None
            )
            
            final_valid = df[col].notna().sum()
            invalid_dates = initial_valid - final_valid
            
            if invalid_dates > 0:
                self.logger.warning(f"  - {col}: {invalid_dates} fechas invalidas convertidas a None")
        
        return df
    
    def _standardize_case(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Estandariza mayúsculas/minúsculas según el tipo de columna.
        """
        self.logger.info("Estandarizando mayúsculas/minúsculas...")
        
        # Title Case para ciertas columnas
        for col in self.TITLECASE_COLUMNS:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: str(x).strip().title() if pd.notna(x) and str(x).strip() not in ['', 'nan', 'None'] else None
                )
        
        # MAYÚSCULAS para otras columnas
        for col in self.UPPERCASE_COLUMNS:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: str(x).upper() if pd.notna(x) and str(x).strip() not in ['', 'nan', 'None'] else None
                )
        
        return df
    
    def _clean_client_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información del cliente.
        """
        self.logger.info("Limpiando información del cliente...")
        
        # Client Name - Title Case (formato: "Martinez, Manuel")
        if 'Client Name' in df.columns:
            df['Client Name'] = df['Client Name'].apply(
                lambda x: str(x).strip().title() if pd.notna(x) and str(x).strip() not in ['', 'nan', 'None'] else None
            )
        
        # Client ID - limpiar
        if 'Client ID' in df.columns:
            df['Client ID'] = df['Client ID'].apply(
                lambda x: str(x).strip() if pd.notna(x) and str(x).strip() not in ['', 'nan', 'None'] else None
            )
        
        # Plan Name - mantener formato original
        if 'Plan Name' in df.columns:
            df['Plan Name'] = df['Plan Name'].apply(
                lambda x: str(x).strip() if pd.notna(x) and str(x).strip() not in ['', 'nan', 'None'] else None
            )
        
        # Renewal Month - convertir número a nombre de mes si es necesario
        if 'Renewal Month' in df.columns:
            month_map = {
                '1': 'January', '01': 'January',
                '2': 'February', '02': 'February',
                '3': 'March', '03': 'March',
                '4': 'April', '04': 'April',
                '5': 'May', '05': 'May',
                '6': 'June', '06': 'June',
                '7': 'July', '07': 'July',
                '8': 'August', '08': 'August',
                '9': 'September', '09': 'September',
                '10': 'October',
                '11': 'November',
                '12': 'December'
            }
            df['Renewal Month'] = df['Renewal Month'].apply(
                lambda x: month_map.get(str(x).strip(), str(x).strip().title()) 
                if pd.notna(x) and str(x).strip() not in ['', 'nan', 'None', '-'] else None
            )
        
        return df
    
    def _clean_agent_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información de agentes.
        """
        self.logger.info("Limpiando información de agentes...")
        
        # Columnas de nombres de agentes (Title Case)
        agent_name_columns = ['Writing Agent', 'Paid Agent', 'Parent Agent', 'Reporting Agent']
        
        for col in agent_name_columns:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: str(x).strip().title() if pd.notna(x) and str(x).strip() not in ['', 'nan', 'None', '-'] else None
                )
        
        # Columnas de TIN (mantener como están)
        tin_columns = ['Writing TIN', 'Paid TIN', 'Parent TIN', 'Reporting TIN']
        
        for col in tin_columns:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: str(x).strip() if pd.notna(x) and str(x).strip() not in ['', 'nan', 'None', '-'] else None
                )
        
        # Funding Type - mantener como está o vacío
        if 'Funding Type' in df.columns:
            df['Funding Type'] = df['Funding Type'].apply(
                lambda x: str(x).strip() if pd.notna(x) and str(x).strip() not in ['', 'nan', 'None', '-'] else None
            )
        
        return df
    
    def _validate_data_integrity(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Validaciones de integridad - SOLO elimina filas completamente vacías.
        """
        self.logger.info("Validando integridad de datos...")
        
        initial_rows = len(df)
        df = df.dropna(how='all')
        empty_rows_removed = initial_rows - len(df)
        
        if empty_rows_removed > 0:
            self.logger.info(f"  - Filas completamente vacías eliminadas: {empty_rows_removed}")
        
        return df
    
    def _fill_empty_with_dash(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Rellena los campos vacíos con '-' para las columnas que lo requieren.
        Esto es consistente con el formato de BigQuery para Anthem.
        """
        self.logger.info("Rellenando campos vacíos con '-'...")
        
        # Columnas que deben tener '-' en lugar de vacío
        dash_columns = [
            'Family ID', 'Group Size', 
            'Reporting Agent', 'Reporting TIN', 
            'Funding Type'
        ]
        
        for col in dash_columns:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: '-' if pd.isna(x) or str(x).strip() in ['', 'nan', 'None'] else x
                )
        
        return df
    
    def _reorder_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Reordena las columnas EXACTAMENTE según el orden especificado para BigQuery.
        """
        self.logger.info("Reordenando columnas según especificación de BigQuery...")
        
        # Ordenar según COLUMN_ORDER (todas deben existir ya)
        df = df[self.COLUMN_ORDER]
        
        self.logger.info(f"  - {len(self.COLUMN_ORDER)} columnas ordenadas correctamente")
        
        return df
    
    def save_data(self, df: pd.DataFrame) -> None:
        """
        Guarda el DataFrame limpio como archivo CSV compatible con BigQuery.
        Incluye la línea de encabezado con fecha que BigQuery espera.
        
        Args:
            df: DataFrame a guardar
            
        Raises:
            Exception: Si hay error al guardar el archivo
        """
        from datetime import datetime
        
        try:
            # Crear directorio de salida si no existe
            self.output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Reemplazar None/NaN con string vacío
            df = df.fillna('')
            
            # Generar la línea de encabezado con fecha (formato que BigQuery espera)
            now = datetime.now()
            header_line = f"List of clients as of  {now.strftime('%m/%d/%Y %I:%M %p')} EST \n"
            
            # Escribir el archivo con la línea de encabezado primero
            with open(self.output_path, 'w', encoding='utf-8', newline='') as f:
                # Escribir línea de encabezado con fecha
                f.write(header_line)
                
                # Escribir el CSV
                df.to_csv(
                    f,
                    index=False,
                    quoting=csv.QUOTE_MINIMAL,
                    quotechar='"',
                    lineterminator='\n'
                )
                
                # IMPORTANTE: Agregar espacio al final del archivo
                # Esto es necesario para compatibilidad con BigQuery
                f.write(' ')
            
            self._cleaned_rows = len(df)
            rows_removed = self._original_rows - self._cleaned_rows
            
            self.logger.info(f"✓ Archivo guardado: {self.output_path}")
            self.logger.info(f"  - Línea de encabezado agregada: {header_line.strip()}")
            self.logger.info(f"  - Filas originales: {self._original_rows}")
            self.logger.info(f"  - Filas finales: {self._cleaned_rows}")
            self.logger.info(f"  - Filas eliminadas: {rows_removed}")
            
        except Exception as e:
            self.logger.error(f"✗ Error guardando archivo: {e}")
            raise