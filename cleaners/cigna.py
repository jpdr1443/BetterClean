"""
Limpiador específico para archivos del carrier Cigna.
"""

import pandas as pd
from cleaners.base import BaseFileCleaner
from typing import List


class CignaCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier Cigna.
    
    Características:
    - Estandariza formato de fechas a MM/DD/YYYY
    - Ordena columnas según especificación
    - Limpia y valida datos
    """
    
    # Orden exacto de columnas según especificación
    COLUMN_ORDER = [
        'Subscriber ID (Detail Case #)',
        'Customer Number (Case ID)',
        'Primary Last Name',
        'Primary First Name',
        'Writing Agent NPN',
        'Writing Agent',
        'Product Type',
        'ON/OFF Exchange',
        'Subsidy',
        'Total Premium',
        'APTC',
        'Premium - Customer Responsibility',
        'Plan Name',
        'Policy Status',
        'Effective Date',
        'Date Application Received',
        'Renewal Month',
        'Paid Through Date',
        'Termination Date',
        'State',
        'Customer Email Address',
        'Customer Phone Number',
        'Application Id',
        'Coverage Status',
        'Agent Start Date',
        'Agent End Date'
    ]
    
    # Columnas con formato fecha
    DATE_COLUMNS = [
        'Effective Date',
        'Date Application Received',
        'Paid Through Date',
        'Termination Date',
        'Agent Start Date',
        'Agent End Date'
    ]
    
    # Columnas numéricas
    NUMERIC_COLUMNS = [
        'Total Premium',
        'APTC',
        'Premium - Customer Responsibility'
    ]
    
    def clean(self) -> pd.DataFrame:
        """
        Ejecuta el proceso de limpieza específico para Cigna.
        
        Returns:
            DataFrame limpio y estandarizado
        """
        df = self.df.copy()
        
        self.logger.info("Iniciando limpieza de archivo Cigna...")
        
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
        # 5. LIMPIEZA DE EMAIL Y TELÉFONO
        # ====================================================================
        df = self._clean_contact_info(df)
        
        # ====================================================================
        # 6. VALIDACIONES DE INTEGRIDAD
        # ====================================================================
        df = self._validate_data_integrity(df)
        
        # ====================================================================
        # 7. ORDENAR COLUMNAS SEGÚN ESPECIFICACIÓN
        # ====================================================================
        df = self._reorder_columns(df)
        
        self.logger.info(f"Limpieza de Cigna completada. Filas finales: {len(df)}")
        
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
        Limpia columnas de texto (nombres, IDs, etc.)
        """
        self.logger.info("Limpiando columnas de texto...")
        
        text_columns = [
            'Subscriber ID (Detail Case #)',
            'Customer Number (Case ID)',
            'Primary Last Name',
            'Primary First Name',
            'Writing Agent NPN',
            'Writing Agent',
            'Product Type',
            'ON/OFF Exchange',
            'Subsidy',
            'Plan Name',
            'Policy Status',
            'State',
            'Application Id',
            'Coverage Status',
            'Renewal Month'
        ]
        
        for col in text_columns:
            if col not in df.columns:
                continue
            
            # Eliminar espacios extra al inicio y final
            df[col] = df[col].astype(str).str.strip()
            
            # Reemplazar strings vacíos y 'nan' con None
            df[col] = df[col].replace(['', 'nan', 'None', 'NaN'], None)
        
        # Normalizar nombres (capitalizar correctamente)
        name_columns = ['Primary Last Name', 'Primary First Name', 'Writing Agent']
        
        for col in name_columns:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: x.title() if pd.notna(x) and x != 'None' else None
                )
        
        # Normalizar estado a mayúsculas
        if 'State' in df.columns:
            df['State'] = df['State'].apply(
                lambda x: x.upper() if pd.notna(x) and x != 'None' else None
            )
        
        # Normalizar ON/OFF Exchange
        if 'ON/OFF Exchange' in df.columns:
            df['ON/OFF Exchange'] = df['ON/OFF Exchange'].apply(
                lambda x: x.upper() if pd.notna(x) and x != 'None' else None
            )
        
        # Normalizar Subsidy
        if 'Subsidy' in df.columns:
            df['Subsidy'] = df['Subsidy'].apply(
                lambda x: x.upper() if pd.notna(x) and x != 'None' else None
            )
        
        return df
    
    def _clean_contact_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información de contacto (email y teléfono).
        """
        self.logger.info("Limpiando información de contacto...")
        
        # Limpiar email
        if 'Customer Email Address' in df.columns:
            df['Customer Email Address'] = df['Customer Email Address'].astype(str).str.strip()
            df['Customer Email Address'] = df['Customer Email Address'].str.lower()
            df['Customer Email Address'] = df['Customer Email Address'].replace(['', 'nan', 'None', 'NaN'], None)
        
        # Limpiar teléfono
        if 'Customer Phone Number' in df.columns:
            df['Customer Phone Number'] = df['Customer Phone Number'].astype(str).str.strip()
            # Eliminar caracteres no numéricos excepto + al inicio
            df['Customer Phone Number'] = df['Customer Phone Number'].apply(
                lambda x: ''.join(filter(str.isdigit, x)) if pd.notna(x) and x not in ['', 'nan', 'None', 'NaN'] else None
            )
        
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