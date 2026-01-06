"""
Limpiador específico para archivos del carrier FloridaBlue.
"""

import pandas as pd
from cleaners.base import BaseFileCleaner
from typing import List


class FloridaBlueCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier FloridaBlue.
    
    Características:
    - Estandariza formato de fechas a MM/DD/YYYY
    - Exactamente 18 columnas en orden específico
    - Elimina columnas extra y agrega columnas faltantes
    - Maneja códigos técnicos (_CD, _ID, _DT, _NM)
    """
    
    # Orden exacto de columnas según especificación (18 columnas)
    COLUMN_ORDER = [
        'MEMBER_FULL_NAME',
        'SEGMENT',
        'AGENT_FULL_NM',
        'PLAN_TYPE',
        'PRODUCT_NAME',
        'MEMBER_COUNTY_NM',
        'IS_SUBSCRIBER',
        'HCC_ID',
        'SOURCE_SYSTEM_CD',
        'MEMBER_CIP_ID',
        'INSPOLICY_ID',
        'PRODUCT_CATEGORY_TYPE_CD',
        'AGENT_AOR',
        'AGENCY_AOR',
        'AOR_CONTRACT_ALIGNMENT_EFCV_DT',
        'AOR_CONTRACT_ALIGNMENT_EPRN_DT',
        'CONTRACT_EFCV_DT',
        'CONTRACT_EPRN_DT'
    ]
    
    # Columnas con formato fecha
    DATE_COLUMNS = [
        'AOR_CONTRACT_ALIGNMENT_EFCV_DT',  # AOR Contract Alignment Effective Date
        'AOR_CONTRACT_ALIGNMENT_EPRN_DT',  # AOR Contract Alignment Expiration Date
        'CONTRACT_EFCV_DT',                 # Contract Effective Date
        'CONTRACT_EPRN_DT'                  # Contract Expiration Date
    ]
    
    # Columnas numéricas (si las hay)
    NUMERIC_COLUMNS = []  # FloridaBlue usa códigos alfanuméricos
    
    def clean(self) -> pd.DataFrame:
        """
        Ejecuta el proceso de limpieza específico para FloridaBlue.
        
        Returns:
            DataFrame limpio y estandarizado
        """
        df = self.df.copy()
        
        self.logger.info("Iniciando limpieza de archivo FloridaBlue...")
        
        # ====================================================================
        # 1. VERIFICAR, NORMALIZAR, ELIMINAR EXTRA Y AGREGAR FALTANTES
        # ====================================================================
        df = self._normalize_column_names(df)
        
        # ====================================================================
        # 2. LIMPIEZA DE COLUMNAS DE FECHA
        # ====================================================================
        df = self._clean_date_columns(df)
        
        # ====================================================================
        # 3. LIMPIEZA DE NOMBRES (MEMBER, AGENT)
        # ====================================================================
        df = self._clean_name_columns(df)
        
        # ====================================================================
        # 4. LIMPIEZA DE IDs
        # ====================================================================
        df = self._clean_id_columns(df)
        
        # ====================================================================
        # 5. LIMPIEZA DE CÓDIGOS (CD)
        # ====================================================================
        df = self._clean_code_columns(df)
        
        # ====================================================================
        # 6. LIMPIEZA DE INFORMACIÓN DE PRODUCTO Y PLAN
        # ====================================================================
        df = self._clean_product_info(df)
        
        # ====================================================================
        # 7. LIMPIEZA DE INFORMACIÓN GEOGRÁFICA
        # ====================================================================
        df = self._clean_geographic_info(df)
        
        # ====================================================================
        # 8. LIMPIEZA DE AGENTE/AGENCIA (AOR)
        # ====================================================================
        df = self._clean_aor_info(df)
        
        # ====================================================================
        # 9. LIMPIEZA DE INDICADORES
        # ====================================================================
        df = self._clean_indicators(df)
        
        # ====================================================================
        # 10. VALIDACIONES DE INTEGRIDAD
        # ====================================================================
        df = self._validate_data_integrity(df)
        
        # ====================================================================
        # 11. ORDENAR COLUMNAS EXACTAMENTE SEGÚN ESPECIFICACIÓN
        # ====================================================================
        df = self._reorder_columns(df)
        
        self.logger.info(f"Limpieza de FloridaBlue completada. Filas finales: {len(df)}")
        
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
        Limpia y estandariza todas las columnas de fecha al formato MM/DD/YYYY.
        """
        self.logger.info("Limpiando columnas de fecha...")
        
        for col in self.DATE_COLUMNS:
            if col not in df.columns:
                self.logger.warning(f"Columna de fecha '{col}' no encontrada")
                continue
            
            # Contar valores antes de la limpieza
            initial_valid = df[col].notna().sum()
            
            # Convertir a datetime
            df[col] = pd.to_datetime(df[col], errors='coerce')
            
            # Convertir al formato MM/DD/YYYY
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
    
    def _clean_name_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia columnas de nombres (miembro y agente).
        """
        self.logger.info("Limpiando columnas de nombres...")
        
        # Nombres - Title Case
        name_columns = ['MEMBER_FULL_NAME', 'AGENT_FULL_NM']
        
        for col in name_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].apply(
                    lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
                )
        
        return df
    
    def _clean_id_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia columnas de IDs.
        """
        self.logger.info("Limpiando columnas de IDs...")
        
        # IDs - limpiar espacios y valores inválidos
        id_columns = [
            'HCC_ID',
            'MEMBER_CIP_ID',
            'INSPOLICY_ID'
        ]
        
        for col in id_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].replace(['', 'nan', 'None', 'NaN'], None)
        
        return df
    
    def _clean_code_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia columnas de códigos (_CD).
        """
        self.logger.info("Limpiando columnas de codigos...")
        
        # Códigos - MAYÚSCULAS
        code_columns = [
            'SOURCE_SYSTEM_CD',
            'PRODUCT_CATEGORY_TYPE_CD'
        ]
        
        for col in code_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip().str.upper()
                df[col] = df[col].replace(['', 'NAN', 'NONE'], None)
        
        return df
    
    def _clean_product_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información de producto y plan.
        """
        self.logger.info("Limpiando informacion de producto y plan...")
        
        # SEGMENT - MAYÚSCULAS
        if 'SEGMENT' in df.columns:
            df['SEGMENT'] = df['SEGMENT'].astype(str).str.strip().str.upper()
            df['SEGMENT'] = df['SEGMENT'].replace(['', 'NAN', 'NONE'], None)
        
        # PLAN_TYPE - MAYÚSCULAS
        if 'PLAN_TYPE' in df.columns:
            df['PLAN_TYPE'] = df['PLAN_TYPE'].astype(str).str.strip().str.upper()
            df['PLAN_TYPE'] = df['PLAN_TYPE'].replace(['', 'NAN', 'NONE'], None)
        
        # PRODUCT_NAME - limpiar (mantener formato original)
        if 'PRODUCT_NAME' in df.columns:
            df['PRODUCT_NAME'] = df['PRODUCT_NAME'].astype(str).str.strip()
            df['PRODUCT_NAME'] = df['PRODUCT_NAME'].replace(['', 'nan', 'None', 'NaN'], None)
        
        return df
    
    def _clean_geographic_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información geográfica.
        """
        self.logger.info("Limpiando informacion geografica...")
        
        # MEMBER_COUNTY_NM - Title Case
        if 'MEMBER_COUNTY_NM' in df.columns:
            df['MEMBER_COUNTY_NM'] = df['MEMBER_COUNTY_NM'].astype(str).str.strip()
            df['MEMBER_COUNTY_NM'] = df['MEMBER_COUNTY_NM'].apply(
                lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
            )
        
        return df
    
    def _clean_aor_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información de AOR (Agent of Record / Agency of Record).
        """
        self.logger.info("Limpiando informacion de AOR...")
        
        # AGENT_AOR - limpiar
        if 'AGENT_AOR' in df.columns:
            df['AGENT_AOR'] = df['AGENT_AOR'].astype(str).str.strip()
            df['AGENT_AOR'] = df['AGENT_AOR'].replace(['', 'nan', 'None', 'NaN'], None)
        
        # AGENCY_AOR - Title Case
        if 'AGENCY_AOR' in df.columns:
            df['AGENCY_AOR'] = df['AGENCY_AOR'].astype(str).str.strip()
            df['AGENCY_AOR'] = df['AGENCY_AOR'].apply(
                lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
            )
        
        return df
    
    def _clean_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia campos de indicadores.
        """
        self.logger.info("Limpiando indicadores...")
        
        # IS_SUBSCRIBER - MAYÚSCULAS (probablemente Y/N o TRUE/FALSE)
        if 'IS_SUBSCRIBER' in df.columns:
            df['IS_SUBSCRIBER'] = df['IS_SUBSCRIBER'].astype(str).str.strip().str.upper()
            df['IS_SUBSCRIBER'] = df['IS_SUBSCRIBER'].replace(['', 'NAN', 'NONE'], None)
        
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