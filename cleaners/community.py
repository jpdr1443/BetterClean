"""
Limpiador específico para archivos del carrier Community.
"""

import pandas as pd
import io
from cleaners.base import BaseFileCleaner
from typing import List

# Import opcional de msoffcrypto
try:
    import msoffcrypto
    HAS_MSOFFCRYPTO = True
except ImportError:
    HAS_MSOFFCRYPTO = False
    print("⚠️  msoffcrypto-tool no está instalado. No se podrán abrir archivos protegidos.")
    print("   Instalar con: pip install msoffcrypto-tool --break-system-packages")


class CommunityCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier Community.
    
    Funcionalidad:
    - Desbloquea archivos Excel protegidos con contraseña
    - Mapea nombres de columnas del formato original al formato requerido
    - Separa "Member Name" en firstName y lastName
    - Convierte columnas numéricas a string y elimina decimales
    - Verifica que todas las columnas requeridas estén presentes
    - Agrega columnas faltantes con valores None
    - Elimina columnas extras no especificadas
    - Ordena columnas según el orden requerido
    """
    
    # Contraseña del archivo (configurable)
    FILE_PASSWORD = "BetterW2025$"
    
    # Mapeo de nombres de columnas: original → requerido
    COLUMN_MAPPING = {
        'DOB': 'memberDOB',
        'Exchange Assigned ID': 'exchangeMemberID',
        'Issuer Assigned ID': 'issuerMemberID',
        'Member Plan ID': 'memberPlanID',
        'Relationship': 'memberRelationship',
        'Plan Effective Date': 'memberPlanEffectiveDate',
        'Monthly Premium': 'memberPlanMonthlyPremium',
        'AutoPay Status': 'autoPay',
        'Payment Status': 'subscriberFinanceStatus',
        'Account Status': 'subscriberSubscriberStatus',
        'Paid Through Date': 'paidThroughDate',
        'Member Plan Name': 'planName',
        'Household Size': 'householdSize',
        'County': 'subscriberCounty',
        'State': 'subscriberState',
        'Zip': 'subscriberZip',
        'Primary Contact': 'primaryContact',
        'Mailing Address': 'mailingAddress',
        'Metal Tier': 'marketplace',
    }
    
    # Orden exacto de columnas requeridas (30 columnas)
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
                # Intentar con contraseña solo si msoffcrypto está disponible
                if HAS_MSOFFCRYPTO:
                    self.logger.info("Intentando desbloquear archivo Excel protegido...")
                    
                    try:
                        decrypted_workbook = io.BytesIO()
                        
                        with open(self.input_path, 'rb') as file:
                            office_file = msoffcrypto.OfficeFile(file)
                            office_file.load_key(password=self.FILE_PASSWORD)
                            office_file.decrypt(decrypted_workbook)
                        
                        decrypted_workbook.seek(0)
                        self.df = pd.read_excel(decrypted_workbook)
                        self.logger.info("✓ Archivo desencriptado exitosamente")
                        
                    except Exception as e:
                        self.logger.warning(f"No se pudo desencriptar con contraseña, intentando sin contraseña: {e}")
                        self.df = pd.read_excel(self.input_path)
                else:
                    # Si no hay msoffcrypto, intentar leer directamente
                    self.logger.warning("msoffcrypto no disponible, intentando leer sin contraseña...")
                    self.df = pd.read_excel(self.input_path)
                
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
        Ejecuta el proceso de limpieza: mapea, separa nombres, convierte tipos y ordena columnas.
        """
        df = self.df.copy()
        
        self.logger.info("=" * 60)
        self.logger.info("INICIANDO LIMPIEZA DE ARCHIVO COMMUNITY")
        self.logger.info("=" * 60)
        
        # Limpiar nombres de columnas (eliminar espacios al inicio/final)
        df.columns = df.columns.str.strip()
        
        self.logger.info(f"\nColumnas originales: {list(df.columns)}")
        
        # ====================================================================
        # 1. SEPARAR "Member Name" EN firstName Y lastName
        # ====================================================================
        if 'Member Name' in df.columns:
            self.logger.info("\n1. Separando 'Member Name' en firstName y lastName...")
            
            # Separar por el primer espacio
            split_names = df['Member Name'].str.split(' ', n=1, expand=True)
            df['memberFirstName'] = split_names[0] if 0 in split_names.columns else None
            df['memberLastName'] = split_names[1] if 1 in split_names.columns else None
            
            self.logger.info(f"✓ 'Member Name' separado en memberFirstName y memberLastName")
            
            # Eliminar la columna original
            df = df.drop(columns=['Member Name'])
        
        # ====================================================================
        # 2. MAPEAR NOMBRES DE COLUMNAS
        # ====================================================================
        self.logger.info("\n2. Mapeando nombres de columnas...")
        
        columns_renamed = 0
        for old_name, new_name in self.COLUMN_MAPPING.items():
            if old_name in df.columns:
                df = df.rename(columns={old_name: new_name})
                self.logger.info(f"  '{old_name}' → '{new_name}'")
                columns_renamed += 1
        
        if columns_renamed > 0:
            self.logger.info(f"✓ {columns_renamed} columnas renombradas")
        else:
            self.logger.info("✓ No se requirieron renombramientos")
        
        # ====================================================================
        # 3. CREAR exchangeSubscriberID = exchangeMemberID
        # ====================================================================
        if 'exchangeMemberID' in df.columns and 'exchangeSubscriberID' not in df.columns:
            self.logger.info("\n3. Creando exchangeSubscriberID a partir de exchangeMemberID...")
            df['exchangeSubscriberID'] = df['exchangeMemberID']
            self.logger.info("✓ exchangeSubscriberID creado")
        
        # ====================================================================
        # 4. CREAR issuerSubscriberID A PARTIR DE issuerMemberID
        # ====================================================================
        if 'issuerMemberID' in df.columns and 'issuerSubscriberID' not in df.columns:
            self.logger.info("\n4. Creando issuerSubscriberID...")
            # Tomar los primeros 10 dígitos de issuerMemberID
            df['issuerSubscriberID'] = df['issuerMemberID'].astype(str).str[:10]
            self.logger.info("✓ issuerSubscriberID creado (primeros 10 dígitos de issuerMemberID)")
        
        # ====================================================================
        # 5. CONVERTIR autoPay: "Not Enrolled" → 0, "Enrolled" → 1
        # ====================================================================
        if 'autoPay' in df.columns:
            self.logger.info("\n5. Convirtiendo autoPay a formato numérico...")
            df['autoPay'] = df['autoPay'].map({
                'Not Enrolled': 0,
                'Enrolled': 1,
                'No': 0,
                'Yes': 1
            })
            df['autoPay'] = df['autoPay'].where(df['autoPay'].notna(), 0).astype(int)
            self.logger.info("✓ autoPay convertido (0=Not Enrolled, 1=Enrolled)")
        
        # ====================================================================
        # 6. CONVERTIR COLUMNAS NUMÉRICAS A STRING Y LIMPIAR DECIMALES
        # ====================================================================
        self.logger.info("\n6. Limpiando columnas numéricas con decimales...")
        
        numeric_to_string_cols = [
            'memberPlanID',
            'householdSize',
            'subscriberZip',
        ]
        
        cleaned_count = 0
        for col in numeric_to_string_cols:
            if col in df.columns:
                df[col] = df[col].astype(str)
                df[col] = df[col].str.replace(r'\.0$', '', regex=True)
                df[col] = df[col].replace(['nan', 'None', ''], None)
                cleaned_count += 1
        
        self.logger.info(f"✓ {cleaned_count} columnas numéricas limpiadas")
        
        # ====================================================================
        # 6.1. LIMPIAR Y AGREGAR PADDING A exchangeMemberID Y exchangeSubscriberID
        # ====================================================================
        self.logger.info("\n6.1. Formateando IDs de Exchange con padding...")
        
        for col in ['exchangeMemberID', 'exchangeSubscriberID']:
            if col in df.columns:
                # Convertir a string, eliminar decimales
                df[col] = df[col].astype(str).str.replace(r'\.0$', '', regex=True)
                # Agregar padding de ceros a la izquierda (10 dígitos)
                df[col] = df[col].str.zfill(10)
                # Reemplazar valores inválidos con None
                df[col] = df[col].replace(['nan', 'None', '0000000000'], None)
        
        self.logger.info("✓ exchangeMemberID y exchangeSubscriberID formateados con padding")
        
        # ====================================================================
        # 6.2. FORMATEAR issuerSubscriberID E issuerMemberID CON PADDING
        # ====================================================================
        self.logger.info("\n6.2. Formateando IDs de Issuer con padding...")
        
        if 'issuerSubscriberID' in df.columns:
            df['issuerSubscriberID'] = df['issuerSubscriberID'].astype(str).str.replace(r'\.0$', '', regex=True)
            df['issuerSubscriberID'] = df['issuerSubscriberID'].str.zfill(10)
            df['issuerSubscriberID'] = df['issuerSubscriberID'].replace(['nan', 'None', '0000000000'], None)
        
        if 'issuerMemberID' in df.columns:
            df['issuerMemberID'] = df['issuerMemberID'].astype(str).str.replace(r'\.0$', '', regex=True)
            df['issuerMemberID'] = df['issuerMemberID'].str.zfill(12)
            df['issuerMemberID'] = df['issuerMemberID'].replace(['nan', 'None', '000000000000'], None)
        
        self.logger.info("✓ issuerSubscriberID e issuerMemberID formateados con padding")
        
        # ====================================================================
        # 6.5. CONVERTIR primaryContact A STRING Y LIMPIAR DECIMAL
        # ====================================================================
        if 'primaryContact' in df.columns:
            self.logger.info("\n6.5. Limpiando primaryContact...")
            # Primero convertir a string para poder manipular
            df['primaryContact'] = df['primaryContact'].astype(str)
            # Eliminar el .0 al final
            df['primaryContact'] = df['primaryContact'].str.replace(r'\.0$', '', regex=True)
            # Reemplazar 'nan' con None
            df['primaryContact'] = df['primaryContact'].replace(['nan', 'None', ''], None)
            self.logger.info("✓ primaryContact limpiado (sin decimal)")
        
        # ====================================================================
        # 6.6. CONVERTIR memberDOB AL FORMATO ISO (YYYY-MM-DDTHH:MM:SS)
        # ====================================================================
        if 'memberDOB' in df.columns:
            self.logger.info("\n6.6. Convirtiendo memberDOB a formato ISO...")
            df['memberDOB'] = pd.to_datetime(df['memberDOB'], errors='coerce')
            # Convertir a string en formato ISO
            df['memberDOB'] = df['memberDOB'].apply(lambda x: x.strftime('%Y-%m-%dT%H:%M:%S') if pd.notna(x) else None)
            self.logger.info("✓ memberDOB convertido a formato ISO")
        
        # ====================================================================
        # 7. IDENTIFICAR COLUMNAS FALTANTES Y AGREGARLAS
        # ====================================================================
        current_columns = set(df.columns)
        required_columns = set(self.COLUMN_ORDER)
        
        self.logger.info(f"\n7. Verificando columnas...")
        self.logger.info(f"Columnas actuales: {len(current_columns)}")
        self.logger.info(f"Columnas requeridas: {len(required_columns)}")
        
        missing_columns = required_columns - current_columns
        if missing_columns:
            self.logger.warning(f"\nColumnas FALTANTES (se agregarán con valores None): {len(missing_columns)}")
            for col in sorted(missing_columns):
                self.logger.warning(f"  - {col}")
                df[col] = None
            self.logger.info(f"✓ {len(missing_columns)} columnas agregadas")
        else:
            self.logger.info("✓ Todas las columnas requeridas están presentes")
        
        # ====================================================================
        # 8. IDENTIFICAR Y ELIMINAR COLUMNAS EXTRAS
        # ====================================================================
        extra_columns = current_columns - required_columns
        if extra_columns:
            self.logger.warning(f"\nColumnas EXTRAS (se eliminarán): {len(extra_columns)}")
            for col in sorted(extra_columns):
                self.logger.warning(f"  - {col}")
            df = df.drop(columns=list(extra_columns))
            self.logger.info(f"✓ {len(extra_columns)} columnas eliminadas")
        else:
            self.logger.info("✓ No hay columnas extras")
        
        # ====================================================================
        # 9. ORDENAR COLUMNAS SEGÚN ESPECIFICACIÓN
        # ====================================================================
        self.logger.info("\n9. Reordenando columnas según especificación...")
        df = df[self.COLUMN_ORDER]
        self.logger.info(f"✓ {len(self.COLUMN_ORDER)} columnas ordenadas correctamente")
        
        # ====================================================================
        # 10. FORZAR COLUMNAS VACÍAS A STRING (NO FLOAT64)
        # ====================================================================
        self.logger.info("\n10. Convirtiendo columnas vacías a string...")
        
        # Estas columnas DEBEN ser string, no float64
        string_columns = [
            'brokerName',
            'effectiveDate',
            'memberFolderCreationDate',
            'memberCreationDate',
            'brokerPolicyStatus',
            'city',
            'memberPlanEndDate'
        ]
        
        for col in string_columns:
            if col in df.columns:
                # Convertir a string, reemplazar 'nan' con None
                df[col] = df[col].astype(str)
                df[col] = df[col].replace(['nan', 'None', ''], None)
        
        self.logger.info(f"✓ {len(string_columns)} columnas forzadas a string")
        
        # ====================================================================
        # RESUMEN FINAL
        # ====================================================================
        self.logger.info("\n" + "=" * 60)
        self.logger.info("LIMPIEZA COMPLETADA")
        self.logger.info(f"Filas totales: {len(df)}")
        self.logger.info(f"Columnas totales: {len(df.columns)}")
        self.logger.info("=" * 60)
        
        return df