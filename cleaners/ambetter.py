"""
Limpiador específico para archivos del carrier Ambetter.
"""

import pandas as pd
from cleaners.base import BaseFileCleaner
from typing import List


class AmbetterCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier Ambetter.
    
    Características:
    - Estandariza formato de fechas a MM/DD/YYYY
    - Exactamente 30 columnas en orden específico
    - Elimina columnas extra y agrega columnas faltantes
    - Limpia información de broker, policy y employer
    """
    
    # Orden exacto de columnas según especificación (30 columnas)
    COLUMN_ORDER = [
        'Broker Name',
        'Broker NPN',
        'Policy Number',
        'Plan Name',
        'Insured First Name',
        'Insured Last Name',
        'Broker Effective Date',
        'Broker Term Date',
        'Policy Effective Date',
        'Policy Term Date',
        'Paid Through Date',
        'Member Responsibility',
        'Monthly Premium Amount',
        'County',
        'State',
        'On/Off Exchange',
        'Exchange Subscriber ID',
        'Member Phone Number',
        'Member Email',
        'Member Date Of Birth',
        'Autopay',
        'Eligible for Commission',
        'Number of Members',
        'Payable Agent',
        'AR Policy Type',
        'ICHRA Indicator',
        'Employer Group Name',
        'Employer Start Date',
        'Employer Subsidy Amount',
        'Employer Subsidy Type'
    ]
    
    # Columnas con formato fecha
    DATE_COLUMNS = [
        'Broker Effective Date',
        'Broker Term Date',
        'Policy Effective Date',
        'Policy Term Date',
        'Paid Through Date',
        'Member Date Of Birth',
        'Employer Start Date'
    ]
    
    # Columnas numéricas
    NUMERIC_COLUMNS = [
        'Member Responsibility',
        'Monthly Premium Amount',
        'Number of Members',
        'Employer Subsidy Amount'
    ]
    
    def clean(self) -> pd.DataFrame:
        """
        Ejecuta el proceso de limpieza específico para Ambetter.
        
        Returns:
            DataFrame limpio y estandarizado
        """
        df = self.df.copy()
        
        self.logger.info("Iniciando limpieza de archivo Ambetter...")
        
        # ====================================================================
        # 1. VERIFICAR, NORMALIZAR, ELIMINAR EXTRA Y AGREGAR FALTANTES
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
        # 4. LIMPIEZA DE INFORMACIÓN DEL BROKER
        # ====================================================================
        df = self._clean_broker_info(df)
        
        # ====================================================================
        # 5. LIMPIEZA DE INFORMACIÓN DEL ASEGURADO
        # ====================================================================
        df = self._clean_insured_info(df)
        
        # ====================================================================
        # 6. LIMPIEZA DE CONTACTO
        # ====================================================================
        df = self._clean_contact_info(df)
        
        # ====================================================================
        # 7. LIMPIEZA DE INFORMACIÓN DE POLICY
        # ====================================================================
        df = self._clean_policy_info(df)
        
        # ====================================================================
        # 8. LIMPIEZA DE INFORMACIÓN GEOGRÁFICA
        # ====================================================================
        df = self._clean_geographic_info(df)
        
        # ====================================================================
        # 9. LIMPIEZA DE INFORMACIÓN DE EMPLOYER/ICHRA
        # ====================================================================
        df = self._clean_employer_info(df)
        
        # ====================================================================
        # 10. LIMPIEZA DE INDICADORES Y FLAGS
        # ====================================================================
        df = self._clean_flags(df)
        
        # ====================================================================
        # 11. VALIDACIONES DE INTEGRIDAD
        # ====================================================================
        df = self._validate_data_integrity(df)
        
        # ====================================================================
        # 12. ORDENAR COLUMNAS EXACTAMENTE SEGÚN ESPECIFICACIÓN
        # ====================================================================
        df = self._reorder_columns(df)
        
        self.logger.info(f"Limpieza de Ambetter completada. Filas finales: {len(df)}")
        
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
    
    def _clean_broker_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información del broker.
        """
        self.logger.info("Limpiando informacion del broker...")
        
        # Broker Name - Title Case
        if 'Broker Name' in df.columns:
            df['Broker Name'] = df['Broker Name'].astype(str).str.strip()
            df['Broker Name'] = df['Broker Name'].apply(
                lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
            )
        
        # Broker NPN - limpiar
        if 'Broker NPN' in df.columns:
            df['Broker NPN'] = df['Broker NPN'].astype(str).str.strip()
            df['Broker NPN'] = df['Broker NPN'].replace(['', 'nan', 'None', 'NaN'], None)
        
        # Payable Agent - Title Case
        if 'Payable Agent' in df.columns:
            df['Payable Agent'] = df['Payable Agent'].astype(str).str.strip()
            df['Payable Agent'] = df['Payable Agent'].apply(
                lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
            )
        
        return df
    
    def _clean_insured_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información del asegurado.
        """
        self.logger.info("Limpiando informacion del asegurado...")
        
        # Nombres - Title Case
        name_columns = ['Insured First Name', 'Insured Last Name']
        for col in name_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].apply(
                    lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
                )
        
        return df
    
    def _clean_contact_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información de contacto (email y teléfono).
        """
        self.logger.info("Limpiando informacion de contacto...")
        
        # Email - lowercase
        if 'Member Email' in df.columns:
            df['Member Email'] = df['Member Email'].astype(str).str.strip().str.lower()
            df['Member Email'] = df['Member Email'].replace(['', 'nan', 'none'], None)
        
        # Teléfono - solo dígitos
        if 'Member Phone Number' in df.columns:
            df['Member Phone Number'] = df['Member Phone Number'].astype(str).str.strip()
            df['Member Phone Number'] = df['Member Phone Number'].apply(
                lambda x: ''.join(filter(str.isdigit, x)) if pd.notna(x) and x not in ['', 'nan', 'None'] else None
            )
        
        return df
    
    def _clean_policy_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información de la póliza.
        """
        self.logger.info("Limpiando informacion de poliza...")
        
        # Policy Number - limpiar
        if 'Policy Number' in df.columns:
            df['Policy Number'] = df['Policy Number'].astype(str).str.strip()
            df['Policy Number'] = df['Policy Number'].replace(['', 'nan', 'None', 'NaN'], None)
        
        # Plan Name - limpiar
        if 'Plan Name' in df.columns:
            df['Plan Name'] = df['Plan Name'].astype(str).str.strip()
            df['Plan Name'] = df['Plan Name'].replace(['', 'nan', 'None', 'NaN'], None)
        
        # Exchange Subscriber ID - limpiar
        if 'Exchange Subscriber ID' in df.columns:
            df['Exchange Subscriber ID'] = df['Exchange Subscriber ID'].astype(str).str.strip()
            df['Exchange Subscriber ID'] = df['Exchange Subscriber ID'].replace(['', 'nan', 'None', 'NaN'], None)
        
        # On/Off Exchange - MAYÚSCULAS
        if 'On/Off Exchange' in df.columns:
            df['On/Off Exchange'] = df['On/Off Exchange'].astype(str).str.strip().str.upper()
            df['On/Off Exchange'] = df['On/Off Exchange'].replace(['', 'NAN', 'NONE'], None)
        
        # AR Policy Type - MAYÚSCULAS
        if 'AR Policy Type' in df.columns:
            df['AR Policy Type'] = df['AR Policy Type'].astype(str).str.strip().str.upper()
            df['AR Policy Type'] = df['AR Policy Type'].replace(['', 'NAN', 'NONE'], None)
        
        return df
    
    def _clean_geographic_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información geográfica.
        """
        self.logger.info("Limpiando informacion geografica...")
        
        # County - Title Case
        if 'County' in df.columns:
            df['County'] = df['County'].astype(str).str.strip()
            df['County'] = df['County'].apply(
                lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
            )
        
        # State - MAYÚSCULAS
        if 'State' in df.columns:
            df['State'] = df['State'].astype(str).str.strip().str.upper()
            df['State'] = df['State'].replace(['', 'NAN', 'NONE'], None)
        
        return df
    
    def _clean_employer_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia información de employer/ICHRA.
        """
        self.logger.info("Limpiando informacion de employer/ICHRA...")
        
        # Employer Group Name - Title Case
        if 'Employer Group Name' in df.columns:
            df['Employer Group Name'] = df['Employer Group Name'].astype(str).str.strip()
            df['Employer Group Name'] = df['Employer Group Name'].apply(
                lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
            )
        
        # Employer Subsidy Type - MAYÚSCULAS
        if 'Employer Subsidy Type' in df.columns:
            df['Employer Subsidy Type'] = df['Employer Subsidy Type'].astype(str).str.strip().str.upper()
            df['Employer Subsidy Type'] = df['Employer Subsidy Type'].replace(['', 'NAN', 'NONE'], None)
        
        # ICHRA Indicator - MAYÚSCULAS
        if 'ICHRA Indicator' in df.columns:
            df['ICHRA Indicator'] = df['ICHRA Indicator'].astype(str).str.strip().str.upper()
            df['ICHRA Indicator'] = df['ICHRA Indicator'].replace(['', 'NAN', 'NONE'], None)
        
        return df
    
    def _clean_flags(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia campos de indicadores/flags.
        """
        self.logger.info("Limpiando indicadores y flags...")
        
        # Autopay - MAYÚSCULAS
        if 'Autopay' in df.columns:
            df['Autopay'] = df['Autopay'].astype(str).str.strip().str.upper()
            df['Autopay'] = df['Autopay'].replace(['', 'NAN', 'NONE'], None)
        
        # Eligible for Commission - MAYÚSCULAS
        if 'Eligible for Commission' in df.columns:
            df['Eligible for Commission'] = df['Eligible for Commission'].astype(str).str.strip().str.upper()
            df['Eligible for Commission'] = df['Eligible for Commission'].replace(['', 'NAN', 'NONE'], None)
        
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