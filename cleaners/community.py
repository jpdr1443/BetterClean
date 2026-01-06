"""
Limpiador específico para archivos del carrier Community.
"""

import pandas as pd
from cleaners.base import BaseFileCleaner
from typing import List


class CommunityCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier Community.
    
    Características:
    - Maneja fechas en formato ISO 8601 (con timestamp y zona horaria)
    - Convierte todas las fechas al formato MM/DD/YYYY
    - Ordena columnas según especificación
    - Elimina columnas extra y agrega columnas faltantes
    """
    
    # Orden exacto de columnas según especificación
    COLUMN_ORDER = [
        'memberFirstName',
        'memberLastName',
        'memberDOB',
        'exchangeMemberID',
        'exchangeSubscriberID',
        'issuerSubscriberID',
        'issuerMemberID',
        'memberPlanID',
        'memberRelationship',
        'subscriberFinanceStatus',
        'subscriberSubscriberStatus',
        'brokerName',
        'memberPlanEffectiveDate',
        'effectiveDate',
        'memberPlanMonthlyPremium',
        'marketplace',
        'memberFolderCreationDate',
        'memberCreationDate',
        'brokerPolicyStatus',
        'paidThroughDate',
        'autoPay',
        'planName',
        'householdSize',
        'subscriberCounty',
        'subscriberState',
        'subscriberZip',
        'primaryContact',
        'mailingAddress',
        'city',
        'memberPlanEndDate'
    ]
    
    # Columnas con formato fecha
    # Incluye fechas con diferentes formatos ISO 8601
    DATE_COLUMNS = [
        'memberDOB',                    # DateTime
        'memberPlanEffectiveDate',      # Fecha estándar
        'effectiveDate',                # Fecha estándar
        'memberFolderCreationDate',     # ISO: 2015-04-06T23:52:07.013-04:00
        'memberCreationDate',           # ISO: 2015-04-06T23:52:07.013-04:00
        'paidThroughDate',              # ISO: 2025-11-30T00:00:00
        'memberPlanEndDate'             # ISO: 2025-12-31T00:00:00
    ]
    
    # Columnas numéricas
    NUMERIC_COLUMNS = [
        'memberPlanMonthlyPremium',
        'householdSize'
    ]
    
    def clean(self) -> pd.DataFrame:
        """
        Ejecuta el proceso de limpieza específico para Community.
        
        Returns:
            DataFrame limpio y estandarizado
        """
        df = self.df.copy()
        
        self.logger.info("Iniciando limpieza de archivo Community...")
        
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
        # 6. LIMPIEZA DE DIRECCIÓN
        # ====================================================================
        df = self._clean_address_info(df)
        
        # ====================================================================
        # 7. LIMPIEZA DE CÓDIGO POSTAL
        # ====================================================================
        df = self._clean_zip_code(df)
        
        # ====================================================================
        # 8. LIMPIEZA DE CAMPOS DE NEGOCIO
        # ====================================================================
        df = self._clean_business_fields(df)
        
        # ====================================================================
        # 9. VALIDACIONES DE INTEGRIDAD
        # ====================================================================
        df = self._validate_data_integrity(df)
        
        # ====================================================================
        # 10. ORDENAR COLUMNAS EXACTAMENTE SEGÚN ESPECIFICACIÓN
        # ====================================================================
        df = self._reorder_columns(df)
        
        self.logger.info(f"Limpieza de Community completada. Filas finales: {len(df)}")
        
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
        Maneja formato ISO 8601 con timestamp y zona horaria.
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
            # Ejemplos que maneja:
            # - 2015-04-06T23:52:07.013-04:00
            # - 2025-11-30T00:00:00
            # - Fechas estándar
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
        Limpia información del miembro (nombres, relación, etc.).
        """
        self.logger.info("Limpiando informacion del miembro...")
        
        # Nombres - Title Case
        name_columns = ['memberFirstName', 'memberLastName', 'brokerName']
        for col in name_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].apply(
                    lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
                )
        
        # Relación - Title Case
        if 'memberRelationship' in df.columns:
            df['memberRelationship'] = df['memberRelationship'].astype(str).str.strip()
            df['memberRelationship'] = df['memberRelationship'].apply(
                lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
            )
        
        return df
    
    def _clean_ids(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia columnas de IDs.
        """
        self.logger.info("Limpiando IDs...")
        
        id_columns = [
            'exchangeMemberID',
            'exchangeSubscriberID',
            'issuerSubscriberID',
            'issuerMemberID',
            'memberPlanID'
        ]
        
        for col in id_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].replace(['', 'nan', 'None', 'NaN'], None)
        
        return df
    
    def _clean_address_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información de dirección.
        """
        self.logger.info("Limpiando informacion de direccion...")
        
        # Direcciones y ciudad - Title Case
        address_columns = ['mailingAddress', 'city', 'subscriberCounty']
        for col in address_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].apply(
                    lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
                )
        
        # Estado - MAYÚSCULAS
        if 'subscriberState' in df.columns:
            df['subscriberState'] = df['subscriberState'].astype(str).str.strip().str.upper()
            df['subscriberState'] = df['subscriberState'].replace(['', 'NAN', 'NONE'], None)
        
        return df
    
    def _clean_zip_code(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia código postal.
        """
        if 'subscriberZip' not in df.columns:
            return df
        
        self.logger.info("Limpiando codigo postal...")
        
        # Convertir a string y eliminar espacios
        df['subscriberZip'] = df['subscriberZip'].astype(str).str.strip()
        
        # Eliminar decimales si existen
        df['subscriberZip'] = df['subscriberZip'].str.replace('.0', '', regex=False)
        
        # Padding con ceros (formato 5 dígitos)
        df['subscriberZip'] = df['subscriberZip'].apply(
            lambda x: x.zfill(5) if x.isdigit() and len(x) <= 5 else x
        )
        
        # Reemplazar valores inválidos
        df['subscriberZip'] = df['subscriberZip'].replace(['nan', 'None', 'NaN', ''], None)
        
        return df
    
    def _clean_business_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia campos de negocio (status, marketplace, plan, etc.).
        """
        self.logger.info("Limpiando campos de negocio...")
        
        # Status - MAYÚSCULAS
        status_columns = [
            'subscriberFinanceStatus',
            'subscriberSubscriberStatus',
            'brokerPolicyStatus'
        ]
        
        for col in status_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip().str.upper()
                df[col] = df[col].replace(['', 'NAN', 'NONE'], None)
        
        # Marketplace - MAYÚSCULAS
        if 'marketplace' in df.columns:
            df['marketplace'] = df['marketplace'].astype(str).str.strip().str.upper()
            df['marketplace'] = df['marketplace'].replace(['', 'NAN', 'NONE'], None)
        
        # Plan Name - mantener como está (puede tener formato específico)
        if 'planName' in df.columns:
            df['planName'] = df['planName'].astype(str).str.strip()
            df['planName'] = df['planName'].replace(['', 'nan', 'None', 'NaN'], None)
        
        # AutoPay - limpiar
        if 'autoPay' in df.columns:
            df['autoPay'] = df['autoPay'].astype(str).str.strip()
            df['autoPay'] = df['autoPay'].replace(['', 'nan', 'None', 'NaN'], None)
        
        # Primary Contact - limpiar
        if 'primaryContact' in df.columns:
            df['primaryContact'] = df['primaryContact'].astype(str).str.strip()
            df['primaryContact'] = df['primaryContact'].replace(['', 'nan', 'None', 'NaN'], None)
        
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