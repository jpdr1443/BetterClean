"""
Limpiador específico para archivos del carrier AmeriHealth.
"""

import pandas as pd
import msoffcrypto
import io
from cleaners.base import BaseFileCleaner
from typing import List


class AmeriHealthCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier AmeriHealth.
    
    Características:
    - Desbloquea archivos Excel protegidos con contraseña
    - Maneja fechas en formato ISO 8601 (con timestamp)
    - Convierte todas las fechas al formato MM/DD/YYYY
    - Exactamente 20 columnas en orden específico
    - Elimina columnas extra y agrega columnas faltantes
    """
    
    # Contraseña del archivo (configurable)
    FILE_PASSWORD = "BetterW2025$"  # CAMBIAR ESTO
    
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
        'DOB',
        'Plan Effective Date',
        'Paid Through Date'
    ]
    
    # Columnas numéricas
    NUMERIC_COLUMNS = [
        'Household Size',
        'Monthly Premium'
    ]
    
    def load_data(self) -> pd.DataFrame:
        """
        Sobrescribe el método load_data para manejar archivos protegidos con contraseña.
        """
        try:
            extension = self.input_path.suffix.lower()
            
            if extension == '.csv':
                # CSV no tiene contraseña, usar método estándar
                for encoding in ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']:
                    try:
                        self.df = pd.read_csv(self.input_path, encoding=encoding)
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    raise ValueError("No se pudo decodificar el archivo CSV")
                    
            elif extension in ['.xlsx', '.xls']:
                self.logger.info("Verificando si el archivo Excel está protegido...")
                
                with open(self.input_path, 'rb') as file:
                    office_file = msoffcrypto.OfficeFile(file)
                    
                    # Verificar si el archivo está encriptado
                    if office_file.is_encrypted():
                        self.logger.info("Archivo encriptado detectado, intentando desbloquear...")
                        
                        # Abrir archivo protegido
                        decrypted_workbook = io.BytesIO()
                        
                        try:
                            office_file.load_key(password=self.FILE_PASSWORD)
                            office_file.decrypt(decrypted_workbook)
                            
                            # Leer el archivo desencriptado
                            decrypted_workbook.seek(0)
                            self.df = pd.read_excel(decrypted_workbook)
                            self.logger.info("✓ Archivo desencriptado exitosamente")
                            
                        except Exception as e:
                            self.logger.error(f"Error al desencriptar: {e}")
                            raise
                    else:
                        # Archivo NO encriptado - leer normalmente
                        self.logger.info("Archivo no encriptado, leyendo directamente...")
                        self.df = pd.read_excel(self.input_path)
                        self.logger.info("✓ Archivo cargado exitosamente")
                
            else:
                raise ValueError(f"Formato no soportado: {extension}")
            
            self._original_rows = len(self.df)
            self.logger.info(f"✓ Archivo cargado: {self.input_path.name} ({self._original_rows} filas, {len(self.df.columns)} columnas)")
            return self.df
            
        except Exception as e:
            self.logger.error(f"✗ Error cargando archivo {self.input_path.name}: {e}")
            raise
    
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
            
            initial_valid = df[col].notna().sum()
            df[col] = pd.to_datetime(df[col], errors='coerce', utc=True)
            df[col] = df[col].apply(
                lambda x: x.strftime('%m/%d/%Y') if pd.notna(x) else None
            )
            
            final_valid = df[col].notna().sum()
            invalid_dates = initial_valid - final_valid
            
            if invalid_dates > 0:
                self.logger.warning(f"  - {col}: {invalid_dates} fechas invalidas convertidas a None")
        
        return df
    
    def _clean_numeric_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia y convierte columnas numéricas.
        """
        self.logger.info("Limpiando columnas numericas...")
        
        for col in self.NUMERIC_COLUMNS:
            if col not in df.columns:
                continue
            
            if df[col].dtype == 'object':
                df[col] = df[col].astype(str).str.replace('$', '', regex=False)
                df[col] = df[col].str.replace(',', '', regex=False)
                df[col] = df[col].str.strip()
            
            initial_valid = df[col].notna().sum()
            df[col] = pd.to_numeric(df[col], errors='coerce')
            final_valid = df[col].notna().sum()
            
            invalid_numbers = initial_valid - final_valid
            if invalid_numbers > 0:
                self.logger.warning(f"  - {col}: {invalid_numbers} valores invalidos convertidos a None")
        
        return df
    
    def _clean_member_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """Limpia información del miembro."""
        self.logger.info("Limpiando informacion del miembro...")
        
        if 'Member Name' in df.columns:
            df['Member Name'] = df['Member Name'].astype(str).str.strip()
            df['Member Name'] = df['Member Name'].apply(
                lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
            )
        
        if 'Relationship' in df.columns:
            df['Relationship'] = df['Relationship'].astype(str).str.strip()
            df['Relationship'] = df['Relationship'].apply(
                lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
            )
        
        return df
    
    def _clean_ids(self, df: pd.DataFrame) -> pd.DataFrame:
        """Limpia columnas de IDs."""
        self.logger.info("Limpiando IDs...")
        
        id_columns = ['Exchange Assigned ID', 'Issuer Assigned ID', 'Member Plan ID']
        
        for col in id_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].replace(['', 'nan', 'None', 'NaN'], None)
        
        return df
    
    def _clean_plan_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """Limpia información del plan."""
        self.logger.info("Limpiando informacion del plan...")
        
        if 'Metal Tier' in df.columns:
            df['Metal Tier'] = df['Metal Tier'].astype(str).str.strip().str.upper()
            df['Metal Tier'] = df['Metal Tier'].replace(['', 'NAN', 'NONE'], None)
        
        if 'Member Plan Name' in df.columns:
            df['Member Plan Name'] = df['Member Plan Name'].astype(str).str.strip()
            df['Member Plan Name'] = df['Member Plan Name'].replace(['', 'nan', 'None', 'NaN'], None)
        
        return df
    
    def _clean_status_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """Limpia campos de status."""
        self.logger.info("Limpiando campos de status...")
        
        status_columns = ['AutoPay Status', 'Payment Status', 'Account Status']
        
        for col in status_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip().str.upper()
                df[col] = df[col].replace(['', 'NAN', 'NONE'], None)
        
        return df
    
    def _clean_address_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """Limpia información de dirección."""
        self.logger.info("Limpiando informacion de direccion...")
        
        address_columns = ['Mailing Address', 'County']
        for col in address_columns:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].apply(
                    lambda x: x.title() if pd.notna(x) and x not in ['', 'nan', 'None'] else None
                )
        
        if 'State' in df.columns:
            df['State'] = df['State'].astype(str).str.strip().str.upper()
            df['State'] = df['State'].replace(['', 'NAN', 'NONE'], None)
        
        if 'Primary Contact' in df.columns:
            df['Primary Contact'] = df['Primary Contact'].astype(str).str.strip()
            df['Primary Contact'] = df['Primary Contact'].replace(['', 'nan', 'None', 'NaN'], None)
        
        return df
    
    def _clean_zip_code(self, df: pd.DataFrame) -> pd.DataFrame:
        """Limpia código postal."""
        if 'Zip' not in df.columns:
            return df
        
        self.logger.info("Limpiando codigo postal...")
        
        df['Zip'] = df['Zip'].astype(str).str.strip()
        df['Zip'] = df['Zip'].str.replace('.0', '', regex=False)
        df['Zip'] = df['Zip'].apply(
            lambda x: x.zfill(5) if x.isdigit() and len(x) <= 5 else x
        )
        df['Zip'] = df['Zip'].replace(['nan', 'None', 'NaN', ''], None)
        
        return df
    
    def _validate_data_integrity(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validaciones de integridad - SOLO elimina filas completamente vacías."""
        self.logger.info("Validando integridad de datos...")
        
        initial_rows = len(df)
        df = df.dropna(how='all')
        empty_rows_removed = initial_rows - len(df)
        
        if empty_rows_removed > 0:
            self.logger.info(f"  - Filas completamente vacias eliminadas: {empty_rows_removed}")
        
        # ✅ ELIMINADO: Ya no elimina duplicados
        # Las filas duplicadas ahora se mantienen
        
        return df
    
    def _reorder_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Reordena columnas."""
        self.logger.info("Reordenando columnas...")
        df = df[self.COLUMN_ORDER]
        self.logger.info(f"  - {len(self.COLUMN_ORDER)} columnas ordenadas")
        return df