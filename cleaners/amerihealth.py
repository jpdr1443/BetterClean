"""
Limpiador específico para archivos del carrier AmeriHealth.
"""

import pandas as pd
from cleaners.base import BaseFileCleaner
from typing import List


class AmeriHealthCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier AmeriHealth.
    
    Características:
    - Maneja fechas en formato ISO 8601 (con timestamp)
    - Convierte todas las fechas al formato MM/DD/YYYY
    - Exactamente 20 columnas en orden específico
    - Elimina columnas extra y agrega columnas faltantes
    """
    
    # Orden exacto de columnas según especificación (20 columnas)
    COLUMN_ORDER = [
        'Member Name',
        'DOB',
        'Exchange Assigned ID',
        'Issuer Assigned ID',
        'Metal Tier',
        'Member Plan ID',
        'Member Plan Name',
        'Household Size',
        'Relationship',
        'Plan Effective Date',
        'Monthly Premium',
        'AutoPay Status',
        'Payment Status',
        'Account Status',
        'Paid Through Date',
        'Primary Contact',
        'Mailing Address',
        'County',
        'State',
        'Zip'
    ]
    
    # Columnas con formato fecha
    DATE_COLUMNS = [
        'DOB',                      # Fecha de nacimiento
        'Plan Effective Date',      # Fecha efectiva del plan
        'Paid Through Date'         # ISO 8601: 2026-12-31T00:00:00
    ]
    
    # Columnas numéricas
    NUMERIC_COLUMNS = [
        'Household Size',
        'Monthly Premium'
    ]
    
    def clean(self) -> pd.DataFrame:
        """
        Ejecuta el proceso de limpieza específico para AmeriHealth.
        
        Returns:
            DataFrame limpio y estandarizado
        """
        df = self.df.copy()
        
        self.logger.info("Iniciando limpieza de archivo AmeriHealth...")
        
        # ====================================================================
        # 1. VERIFICAR, NORMALIZAR, ELIMINAR EXTRA Y AGREGAR FALTANTES
        # ====================================================================
        df = self._normalize_column_names(df)
        
        # ====================================================================
        # 2. LIMPIEZA DE COLUMNAS DE FECHA (ISO 8601 → MM/DD/YYYY)
        # ====================================================================
        df = self._clean_date_columns(df)
        
        # ====================================================================
        # 3. LIMPIEZA DE COLUMNAS NUMÉRICAS
        # ====================================================================
        df = self._clean_numeric_columns(df)
        
        # ====================================================================
        # 4. LIMPIEZA DE INFORMACIÓN DEL MIEMBRO
        # ====================================================================
        df = self._clean_member_info(df)
        
        # ====================================================================
        # 5. LIMPIEZA DE IDs
        # ====================================================================
        df = self._clean_ids(df)
        
        # ====================================================================
        # 6. LIMPIEZA DE PLAN
        # ====================================================================
        df = self._clean_plan_info(df)
        
        # ====================================================================
        # 7. LIMPIEZA DE STATUS
        # ====================================================================
        df = self._clean_status_fields(df)
        
        # ====================================================================
        # 8. LIMPIEZA DE DIRECCIÓN
        # ====================================================================
        df = self._clean_address_info(df)
        
        # ====================================================================
        # 9. LIMPIEZA DE CÓDIGO POSTAL
        # ====================================================================
        df = self._clean_zip_code(df)
        
        # ====================================================================
        # 10. VALIDACIONES DE INTEGRIDAD
        # ====================================================================
        df = self._validate_data_integrity(df)
        
        # ====================================================================
        # 11. ORDENAR COLUMNAS EXACTAMENTE SEGÚN ESPECIFICACIÓN
        # ====================================================================
        df = self._reorder_columns(df)
        
        self.logger.info(f"Limpieza de AmeriHealth completada. Filas finales: {len(df)}")
        
        return df
    
    def _normalize_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normaliza columnas: elimina espacios, elimina extra, agrega faltantes.
        """
        self.logger.info("Normalizando nombres de columnas...")
        
        # Eliminar espacios al inicio y final
        df.columns = df.columns.str.strip()
        
        # Identificar columnas faltantes y agregarlas
        missing_columns = set(self.COLUMN_ORDER) - set(df.columns)
        if missing_columns:
            self.logger.warning(f"Columnas faltantes (se agregaran con valores None): {missing_columns}")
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
    
    def _clean_date_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia y estandariza todas las columnas de fecha.
        Maneja formato ISO 8601 con timestamp.
        Convierte todo a formato MM/DD/YYYY.
        """
        self.logger.info("Limpiando columnas de fecha (ISO 8601 -> MM/DD/YYYY)...")
        
        for col in self.DATE_COLUMNS:
            if col not in df.columns:
                self.logger.warning(f"Columna de fecha '{col}' no encontrada")
                continue
            
            # Contar valores antes de la limpieza
            initial_valid = df[col].notna().sum()
            
            # Convertir a datetime - pandas maneja automáticamente ISO 8601
            # Ejemplos: 2026-12-31T00:00:00, fechas estándar
            df[col] = pd.to_datetime(df[col], errors='coerce', utc=True)
            
            # Convertir al formato MM/DD/YYYY (solo fecha, sin hora)
            df[col] = df[col].apply(
                lambda x: x.strftime('%m/%d/%Y') if pd.notna(x) else None
            )
            
            # Contar valores después de la limpieza
            final_valid = df[col].notna().sum()
            invalid_dates = initial_valid - final_valid
            
            if invalid_dates > 0:
                self.logger.warning(
                    f"  - {col}: {invalid_dates} fechas invalidas convertidas a None"
                )
        
        return df
    
    def _clean_numeric_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia y convierte columnas numéricas.
        """
        self.logger.info("Limpiando columnas numericas...")
        
        for col in self.NUMERIC_COLUMNS:
            if col not in df.columns:
                self.logger.warning(f"Columna numerica '{col}' no encontrada")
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
                    f"  - {col}: {invalid_numbers} valores invalidos convertidos a None"
                )
        
        return df
    
    def _clean_member_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información del miembro (nombre, relación).
        """
        self.logger.info("Limpiando informacion del miembro...")
        
        # Member Name - Title Case
        if 'Member Name' in df.columns:
            df['Member Name'] = df['Member Name'].astype(str).str.strip()
            df['Member Name'] = df['Member Name'].apply(
                lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
            )
        
        # Relationship - Title Case
        if 'Relationship' in df.columns:
            df['Relationship'] = df['Relationship'].astype(str).str.strip()
            df['Relationship'] = df['Relationship'].apply(
                lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
            )
        
        return df
    
    def _clean_ids(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia columnas de IDs.
        """
        self.logger.info("Limpiando IDs...")
        
        id_columns = [
            'Exchange Assigned ID',
            'Issuer Assigned ID',
            'Member Plan ID'
        ]
        
        for col in id_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].replace(['', 'nan', 'None', 'NaN'], None)
        
        return df
    
    def _clean_plan_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información del plan.
        """
        self.logger.info("Limpiando informacion del plan...")
        
        # Metal Tier - MAYÚSCULAS (Bronze, Silver, Gold, Platinum)
        if 'Metal Tier' in df.columns:
            df['Metal Tier'] = df['Metal Tier'].astype(str).str.strip().str.upper()
            df['Metal Tier'] = df['Metal Tier'].replace(['', 'NAN', 'NONE'], None)
        
        # Member Plan Name - mantener formato original
        if 'Member Plan Name' in df.columns:
            df['Member Plan Name'] = df['Member Plan Name'].astype(str).str.strip()
            df['Member Plan Name'] = df['Member Plan Name'].replace(['', 'nan', 'None', 'NaN'], None)
        
        return df
    
    def _clean_status_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia campos de status.
        """
        self.logger.info("Limpiando campos de status...")
        
        # Status - MAYÚSCULAS
        status_columns = [
            'AutoPay Status',
            'Payment Status',
            'Account Status'
        ]
        
        for col in status_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip().str.upper()
                df[col] = df[col].replace(['', 'NAN', 'NONE'], None)
        
        return df
    
    def _clean_address_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información de dirección.
        """
        self.logger.info("Limpiando informacion de direccion...")
        
        # Mailing Address y County - Title Case
        address_columns = ['Mailing Address', 'County']
        for col in address_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].apply(
                    lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
                )
        
        # State - MAYÚSCULAS
        if 'State' in df.columns:
            df['State'] = df['State'].astype(str).str.strip().str.upper()
            df['State'] = df['State'].replace(['', 'NAN', 'NONE'], None)
        
        # Primary Contact - limpiar
        if 'Primary Contact' in df.columns:
            df['Primary Contact'] = df['Primary Contact'].astype(str).str.strip()
            df['Primary Contact'] = df['Primary Contact'].replace(['', 'nan', 'None', 'NaN'], None)
        
        return df
    
    def _clean_zip_code(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia código postal.
        """
        if 'Zip' not in df.columns:
            return df
        
        self.logger.info("Limpiando codigo postal...")
        
        # Convertir a string y eliminar espacios
        df['Zip'] = df['Zip'].astype(str).str.strip()
        
        # Eliminar decimales si existen
        df['Zip'] = df['Zip'].str.replace('.0', '', regex=False)
        
        # Padding con ceros (formato 5 dígitos)
        df['Zip'] = df['Zip'].apply(
            lambda x: x.zfill(5) if x.isdigit() and len(x) <= 5 else x
        )
        
        # Reemplazar valores inválidos
        df['Zip'] = df['Zip'].replace(['nan', 'None', 'NaN', ''], None)
        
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
            self.logger.info(f"  - Filas completamente vacias eliminadas: {empty_rows_removed}")
        
        # Eliminar duplicados completos
        initial_rows = len(df)
        df = df.drop_duplicates()
        duplicates_removed = initial_rows - len(df)
        
        if duplicates_removed > 0:
            self.logger.info(f"  - Duplicados completos eliminados: {duplicates_removed}")
        
        return df
    
    def _reorder_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Reordena las columnas EXACTAMENTE según el orden especificado.
        """
        self.logger.info("Reordenando columnas segun especificacion...")
        
        # Ordenar según COLUMN_ORDER (todas deben existir ya)
        df = df[self.COLUMN_ORDER]
        
        self.logger.info(f"  - {len(self.COLUMN_ORDER)} columnas ordenadas correctamente")
        
        return df