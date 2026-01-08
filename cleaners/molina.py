"""
Limpiador específico para archivos del carrier Molina.
"""

import pandas as pd
from cleaners.base import BaseFileCleaner
from typing import List


class MolinaCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier Molina.
    
    Características:
    - Estandariza formato de fechas a MM/DD/YYYY
    - Ordena columnas según especificación
    - Limpia y valida datos
    """
    
    # Orden exacto de columnas según especificación
    COLUMN_ORDER = [
        'Broker_NPN',
        'Broker_First_Name',
        'Broker_Last_Name',
        'Member_First_Name',
        'Member_Last_Name',
        'Address1',
        'Address2',
        'City',
        'State',
        'Zip',
        'State.1',
        'dob',
        'Gender',
        'Application_Date',
        'Effective_date',
        'Product',
        'End_Date',
        'Status',
        'Member_Premium',
        'Total_Premium',
        'Paid_Through_Date',
        'Net_Due_Amount',
        'Scheduled_Term_Date',
        'HIX_ID',
        'Subscriber_ID',
        'Member_Count',
        'Member_Bussiness_Phone',
        'Original_Effective_Date',
        'Broker_Start_Date',
        'Broker_End_Date'
    ]
    
    # Columnas con formato fecha
    # CORRECCIÓN: Se agregó 'Scheduled_Term_Date' para evitar errores cuando la columna viene vacía
    DATE_COLUMNS = [
        'dob',
        'Application_Date',
        'Effective_date',
        'End_Date',
        'Paid_Through_Date',
        'Original_Effective_Date',
        'Broker_Start_Date',
        'Broker_End_Date',
        'Scheduled_Term_Date'
    ]
    
    # Columnas numéricas
    NUMERIC_COLUMNS = [
        'Member_Premium',
        'Total_Premium',
        'Net_Due_Amount',
        'Member_Count'
    ]
    
    def clean(self) -> pd.DataFrame:
        """
        Ejecuta el proceso de limpieza específico para Molina.
        
        Returns:
            DataFrame limpio y estandarizado
        """
        df = self.df.copy()
        
        self.logger.info("Iniciando limpieza de archivo Molina...")
        
        # ====================================================================
        # 1. VERIFICAR Y NORMALIZAR NOMBRES DE COLUMNAS
        # ====================================================================
        df = self._normalize_column_names(df)
        
        # ====================================================================
        # 2. LIMPIEZA DE COLUMNAS DE FECHA
        # ====================================================================
        df = self._clean_date_columns(df)
        
        # ====================================================================
        # 3. LIMPIEZA DE COLUMNAS NUMÉRICAS
        # ====================================================================
        df = self._clean_numeric_columns(df)
        
        # ====================================================================
        # 4. LIMPIEZA DE COLUMNAS DE TEXTO
        # ====================================================================
        df = self._clean_text_columns(df)
        
        # ====================================================================
        # 5. LIMPIEZA DE CÓDIGOS POSTALES
        # ====================================================================
        df = self._clean_zip_codes(df)
        
        # ====================================================================
        # 5.5. LIMPIEZA DE NÚMEROS DE TELÉFONO
        # ====================================================================
        df = self._clean_phone_numbers(df)
        
        # ====================================================================
        # 6. VALIDACIONES DE INTEGRIDAD
        # ====================================================================
        df = self._validate_data_integrity(df)
        
        # ====================================================================
        # 7. ORDENAR COLUMNAS SEGÚN ESPECIFICACIÓN
        # ====================================================================
        df = self._reorder_columns(df)
        
        self.logger.info(f"Limpieza de Molina completada. Filas finales: {len(df)}")
        
        return df
    
    def _normalize_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normaliza los nombres de columnas (elimina espacios extra, etc.)
        """
        self.logger.info("Normalizando nombres de columnas...")
        
        # Eliminar espacios al inicio y final de nombres de columnas
        df.columns = df.columns.str.strip()
        
        # Verificar columnas faltantes
        missing_columns = set(self.COLUMN_ORDER) - set(df.columns)
        if missing_columns:
            self.logger.warning(f"Columnas faltantes en el archivo: {missing_columns}")
        
        # Verificar y eliminar columnas extra
        extra_columns = set(df.columns) - set(self.COLUMN_ORDER)
        if extra_columns:
            self.logger.info(f"Columnas adicionales encontradas (seran eliminadas): {extra_columns}")
            df = df.drop(columns=list(extra_columns))
            self.logger.info(f"  - {len(extra_columns)} columnas eliminadas")
        
        return df
    
    def _clean_date_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia y estandariza todas las columnas de fecha al formato MM/DD/YYYY.
        """
        self.logger.info("Limpiando columnas de fecha...")
        
        for col in self.DATE_COLUMNS:
            if col not in df.columns:
                self.logger.warning(f"Columna de fecha '{col}' no encontrada")
                continue
            
            # Contar valores antes de la limpieza
            initial_valid = df[col].notna().sum()
            
            # Convertir a datetime (pandas intentará diferentes formatos automáticamente)
            df[col] = pd.to_datetime(df[col], errors='coerce')
            
            # Convertir al formato MM/DD/YYYY
            # Solo formatear los valores no nulos
            df[col] = df[col].apply(
                lambda x: x.strftime('%m/%d/%Y') if pd.notna(x) else None
            )
            
            # Contar valores después de la limpieza
            final_valid = df[col].notna().sum()
            invalid_dates = initial_valid - final_valid
            
            if invalid_dates > 0:
                self.logger.warning(
                    f"  - {col}: {invalid_dates} fechas inválidas convertidas a None"
                )
        
        return df
    
    def _clean_numeric_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia y convierte columnas numéricas.
        """
        self.logger.info("Limpiando columnas numéricas...")
        
        for col in self.NUMERIC_COLUMNS:
            if col not in df.columns:
                self.logger.warning(f"Columna numérica '{col}' no encontrada")
                continue
            
            # Eliminar símbolos de moneda y comas si existen
            if df[col].dtype == 'object':
                df[col] = df[col].astype(str).str.replace('$', '', regex=False)
                df[col] = df[col].str.replace(',', '', regex=False)
                df[col] = df[col].str.strip()
            
            # Convertir a numérico
            initial_valid = df[col].notna().sum()
            df[col] = pd.to_numeric(df[col], errors='coerce')
            final_valid = df[col].notna().sum()
            
            invalid_numbers = initial_valid - final_valid
            if invalid_numbers > 0:
                self.logger.warning(
                    f"  - {col}: {invalid_numbers} valores inválidos convertidos a None"
                )
        
        return df
    
    def _clean_text_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia columnas de texto (nombres, direcciones, etc.)
        """
        self.logger.info("Limpiando columnas de texto...")
        
        text_columns = [
            'Broker_First_Name', 'Broker_Last_Name',
            'Member_First_Name', 'Member_Last_Name',
            'Address1', 'Address2', 'City', 'State', 'State.1',
            'Gender', 'Product', 'Status',
            'HIX_ID', 'Subscriber_ID'
        ]
        
        for col in text_columns:
            if col not in df.columns:
                continue
            
            # Eliminar espacios extra al inicio y final
            df[col] = df[col].astype(str).str.strip()
            
            # Reemplazar strings vacíos y 'nan' con None
            df[col] = df[col].replace(['', 'nan', 'None', 'NaN'], None)
        
        # Normalizar nombres (capitalizar correctamente)
        name_columns = [
            'Broker_First_Name', 'Broker_Last_Name',
            'Member_First_Name', 'Member_Last_Name', 'City'
        ]
        
        for col in name_columns:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: x.title() if pd.notna(x) and x != 'None' else None
                )
        
        # Normalizar estados a mayúsculas
        for col in ['State', 'State.1']:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: x.upper() if pd.notna(x) and x != 'None' else None
                )
        
        # Normalizar Gender
        if 'Gender' in df.columns:
            df['Gender'] = df['Gender'].apply(
                lambda x: x.upper() if pd.notna(x) and x != 'None' else None
            )
        
        return df
    
    def _clean_zip_codes(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia y estandariza códigos postales.
        """
        if 'Zip' not in df.columns:
            return df
        
        self.logger.info("Limpiando códigos postales...")
        
        # Convertir a string y eliminar espacios
        df['Zip'] = df['Zip'].astype(str).str.strip()
        
        # Eliminar decimales si existen (ej: 12345.0 -> 12345)
        df['Zip'] = df['Zip'].str.replace('.0', '', regex=False)
        
        # Asegurar formato de 5 dígitos (padding con ceros a la izquierda si es necesario)
        df['Zip'] = df['Zip'].apply(
            lambda x: x.zfill(5) if x.isdigit() and len(x) <= 5 else x
        )
        
        # Reemplazar valores inválidos
        df['Zip'] = df['Zip'].replace(['nan', 'None', 'NaN', ''], None)
        
        return df
    
    def _clean_phone_numbers(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia y estandariza números de teléfono.
        """
        if 'Member_Bussiness_Phone' not in df.columns:
            return df
        
        self.logger.info("Limpiando números de teléfono...")
        
        # Convertir a string
        df['Member_Bussiness_Phone'] = df['Member_Bussiness_Phone'].astype(str).str.strip()
        
        # Eliminar decimales (ej: 4407245537.0 -> 4407245537)
        df['Member_Bussiness_Phone'] = df['Member_Bussiness_Phone'].str.replace('.0', '', regex=False)
        df['Member_Bussiness_Phone'] = df['Member_Bussiness_Phone'].str.replace('.', '', regex=False)
        
        # Eliminar guiones, paréntesis y espacios si existen
        df['Member_Bussiness_Phone'] = df['Member_Bussiness_Phone'].str.replace('-', '', regex=False)
        df['Member_Bussiness_Phone'] = df['Member_Bussiness_Phone'].str.replace('(', '', regex=False)
        df['Member_Bussiness_Phone'] = df['Member_Bussiness_Phone'].str.replace(')', '', regex=False)
        df['Member_Bussiness_Phone'] = df['Member_Bussiness_Phone'].str.replace(' ', '', regex=False)
        
        # Mantener solo dígitos
        df['Member_Bussiness_Phone'] = df['Member_Bussiness_Phone'].apply(
            lambda x: ''.join(filter(str.isdigit, x)) if pd.notna(x) and x not in ['nan', 'None', ''] else None
        )
        
        # Reemplazar valores inválidos con None
        df['Member_Bussiness_Phone'] = df['Member_Bussiness_Phone'].replace(['', 'nan', 'None', 'NaN'], None)
        
        return df
    
    def _validate_data_integrity(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Realiza validaciones de integridad de datos.
        """
        self.logger.info("Validando integridad de datos...")
        
        initial_rows = len(df)
        
        # Eliminar filas completamente vacías
        df = df.dropna(how='all')
        empty_rows_removed = initial_rows - len(df)
        
        if empty_rows_removed > 0:
            self.logger.info(f"  - Filas completamente vacías eliminadas: {empty_rows_removed}")
        
        # Eliminar duplicados completos (todas las columnas iguales)
        initial_rows = len(df)
        df = df.drop_duplicates()
        duplicates_removed = initial_rows - len(df)
        
        if duplicates_removed > 0:
            self.logger.info(f"  - Duplicados completos eliminados: {duplicates_removed}")
        
        return df
    
    def _reorder_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Reordena las columnas según el orden especificado.
        Solo incluye las columnas que existen en el DataFrame.
        """
        self.logger.info("Reordenando columnas...")
        
        # Filtrar solo las columnas que existen
        existing_columns = [col for col in self.COLUMN_ORDER if col in df.columns]
        
        # Agregar columnas extra al final si existen
        extra_columns = [col for col in df.columns if col not in self.COLUMN_ORDER]
        
        final_order = existing_columns + extra_columns
        
        df = df[final_order]
        
        self.logger.info(f"  - Columnas ordenadas: {len(existing_columns)} estándar")
        if extra_columns:
            self.logger.info(f"  - Columnas adicionales al final: {extra_columns}")
        
        return df
