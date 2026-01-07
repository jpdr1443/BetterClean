"""
Limpiador específico para archivos del carrier United.
"""

import pandas as pd
import csv
from cleaners.base import BaseFileCleaner
from typing import List


class UnitedCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier United.
    
    Funcionalidad:
    - Salta las 2 primeras filas de metadata
    - Detecta el delimitador automáticamente
    - Convierte columnas numéricas a string y elimina decimales
    - Verifica que todas las columnas requeridas estén presentes
    - Agrega columnas faltantes con valores None
    - Elimina columnas extras no especificadas
    - Ordena columnas según el orden requerido
    - Guarda con formato correcto (comillas dobles en todos los campos)
    """
    
    # Orden exacto de columnas requeridas
    COLUMN_ORDER = [
        'agentId',
        'agentIdStatus',
        'agentName',
        'agentEmail',
        'agentNpn',
        'memberFirstName',
        'memberLastName',
        'dateOfBirth',
        'memberEmail',
        'memberPhone',
        'memberAddress1',
        'memberAddress2',
        'memberCity',
        'memberState',
        'memberZip',
        'memberStatus',
        'memberCounty',
        'memberNumber',
        'policyEffectiveDate',
        'Agent_of_Record',
        'contract',
        'pbp',
        'segmentId',
        'applicationNumber',
        'policyTermDate',
        'product',
        'termReasonCode',
        'individualID',
        'householdID',
        'memberNumber_29',
        'mbiNumber',
        'secondaryPhoneNum',
        'planStatus',
        'planName',
        'IFP___Plan_Type',
        'IFP___GRGRID',
        'IFP___Renewal',
        'secondaryAddressLine1',
        'secondaryAddressLine2',
        'secondaryAddressMemberCity',
        'secondaryAddressMemberState',
        'secondaryAddressMemberZip',
        'secondaryAddressMemberCounty',
        'IFP___FFM_APP_ID',
        'nmaName80',
        'nmaWidStatus80',
        'nmaNpn80',
        'nmaName70',
        'nmaWidStatus70',
        'nmaNpn70',
        'nmaName60',
        'nmaWidStatus60',
        'nmaNpn60',
        'fmoName50',
        'fmoWidStatus50',
        'fmoNpn50',
        'mgaName40',
        'mgaWidStatus40',
        'mgaNpn40',
        'gaName30',
        'gaWidStatus30',
        'gaNpn30',
        'agentName20',
        'agentWidStatus20',
        'agentWid20',
        'agentNpn20',
        'solicitorName10',
        'solicitorWidStatus10',
        'solicitorWid10',
        'solicitorNpn10'
    ]
    
    def load_data(self) -> pd.DataFrame:
        """
        Carga el archivo saltando las 2 primeras filas (metadata).
        Los headers están en la fila 3 (índice 2).
        Detecta el delimitador automáticamente.
        """
        try:
            extension = self.input_path.suffix.lower()
            
            if extension == '.csv':
                self.logger.info("Cargando CSV: Saltando 2 filas de metadata")
                
                # Detectar delimitador leyendo las primeras líneas después del skip
                delimiter = ','  # Default
                try:
                    with open(self.input_path, 'r', encoding='utf-8', errors='ignore') as f:
                        # Saltar las 2 primeras líneas
                        f.readline()
                        f.readline()
                        # Leer las siguientes 3 líneas para detectar delimitador
                        sample = ''.join([f.readline() for _ in range(3)])
                        if sample:
                            sniffer = csv.Sniffer()
                            delimiter = sniffer.sniff(sample).delimiter
                            self.logger.info(f"Delimitador detectado: '{delimiter}'")
                except Exception as e:
                    self.logger.warning(f"No se pudo detectar delimitador, usando coma por defecto: {e}")
                
                # Cargar CSV con el delimitador detectado, saltando 2 filas
                for encoding in ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']:
                    try:
                        self.df = pd.read_csv(
                            self.input_path, 
                            encoding=encoding, 
                            skiprows=2,
                            sep=delimiter,
                            quotechar='"',
                            doublequote=True,
                            skipinitialspace=True
                        )
                        self.logger.info(f"Encoding utilizado: {encoding}")
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    raise ValueError("No se pudo decodificar el archivo CSV")
                    
            elif extension in ['.xlsx', '.xls']:
                self.logger.info("Cargando Excel: Saltando 2 filas de metadata")
                self.df = pd.read_excel(self.input_path, skiprows=2)
                
            else:
                raise ValueError(f"Formato no soportado: {extension}")
            
            # Limpiar nombres de columnas (eliminar espacios en blanco)
            self.df.columns = self.df.columns.str.strip()
            
            self._original_rows = len(self.df)
            self.logger.info(f"✓ Archivo cargado: {self.input_path.name}")
            self.logger.info(f"  - Filas: {self._original_rows}")
            self.logger.info(f"  - Columnas: {len(self.df.columns)}")
            self.logger.info(f"  - Primeras 5 columnas: {list(self.df.columns)[:5]}")
            
            return self.df
            
        except Exception as e:
            self.logger.error(f"✗ Error cargando archivo {self.input_path.name}: {e}")
            raise
    
    def clean(self) -> pd.DataFrame:
        """
        Ejecuta el proceso de limpieza: verifica, agrega y ordena columnas.
        """
        df = self.df.copy()
        
        self.logger.info("=" * 60)
        self.logger.info("INICIANDO LIMPIEZA DE ARCHIVO UNITED")
        self.logger.info("=" * 60)
        
        # ====================================================================
        # 1. CONVERTIR COLUMNAS NUMÉRICAS A STRING Y LIMPIAR DECIMALES
        # ====================================================================
        self.logger.info("\n1. Limpiando columnas numéricas con decimales...")
        
        # Columnas que pueden tener decimales no deseados (.0)
        numeric_to_string_cols = [
            'agentId', 'agentNpn', 'memberNumber', 'applicationNumber',
            'individualID', 'householdID', 'memberNumber_29', 'mbiNumber',
            'pbp', 'segmentId', 'agentWid20', 'solicitorWid10',
            'nmaNpn80', 'nmaNpn70', 'nmaNpn60', 'fmoNpn50', 
            'mgaNpn40', 'gaNpn30', 'agentNpn20', 'solicitorNpn10'
        ]
        
        cleaned_count = 0
        for col in numeric_to_string_cols:
            if col in df.columns:
                # Convertir a string
                df[col] = df[col].astype(str)
                # Eliminar '.0' al final
                df[col] = df[col].str.replace(r'\.0$', '', regex=True)
                # Reemplazar 'nan' y valores vacíos con None
                df[col] = df[col].replace(['nan', 'None', ''], None)
                cleaned_count += 1
        
        self.logger.info(f"✓ {cleaned_count} columnas numéricas limpiadas")
        
        # ====================================================================
        # 2. LIMPIAR memberStatus (puede estar vacío/NaN)
        # ====================================================================
        if 'memberStatus' in df.columns:
            self.logger.info("\n2. Limpiando memberStatus...")
            df['memberStatus'] = df['memberStatus'].astype(str).str.strip()
            df['memberStatus'] = df['memberStatus'].replace(['nan', 'None', ''], None)
            # Si tiene valor, convertir a mayúsculas
            df['memberStatus'] = df['memberStatus'].apply(
                lambda x: x.upper() if pd.notna(x) and x not in ['nan', 'None', '', 'NAN'] else None
            )
            self.logger.info("✓ memberStatus limpiado")
        
        # ====================================================================
        # 3. LIMPIAR CÓDIGOS POSTALES (eliminar .0)
        # ====================================================================
        if 'memberZip' in df.columns:
            self.logger.info("\n3. Limpiando códigos postales...")
            df['memberZip'] = df['memberZip'].astype(str)
            df['memberZip'] = df['memberZip'].str.replace(r'\.0$', '', regex=True)
            df['memberZip'] = df['memberZip'].replace(['nan', 'None', ''], None)
            # Padding con ceros si es necesario
            df['memberZip'] = df['memberZip'].apply(
                lambda x: x.zfill(5) if x and x.isdigit() and len(x) <= 5 else x
            )
            self.logger.info("✓ Códigos postales limpiados")
        
        if 'secondaryAddressMemberZip' in df.columns:
            df['secondaryAddressMemberZip'] = df['secondaryAddressMemberZip'].astype(str)
            df['secondaryAddressMemberZip'] = df['secondaryAddressMemberZip'].str.replace(r'\.0$', '', regex=True)
            df['secondaryAddressMemberZip'] = df['secondaryAddressMemberZip'].replace(['nan', 'None', ''], None)
            df['secondaryAddressMemberZip'] = df['secondaryAddressMemberZip'].apply(
                lambda x: x.zfill(5) if x and x.isdigit() and len(x) <= 5 else x
            )
        
        # Identificar columnas actuales
        current_columns = set(df.columns)
        required_columns = set(self.COLUMN_ORDER)
        
        self.logger.info(f"\nColumnas actuales: {len(current_columns)}")
        self.logger.info(f"Columnas requeridas: {len(required_columns)}")
        
        # ====================================================================
        # 4. IDENTIFICAR COLUMNAS FALTANTES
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
        # 5. IDENTIFICAR Y ELIMINAR COLUMNAS EXTRAS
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
        # 6. ORDENAR COLUMNAS SEGÚN ESPECIFICACIÓN
        # ====================================================================
        self.logger.info("\nReordenando columnas según especificación...")
        df = df[self.COLUMN_ORDER]
        self.logger.info(f"✓ {len(self.COLUMN_ORDER)} columnas ordenadas correctamente")
        
        # ====================================================================
        # RESUMEN FINAL
        # ====================================================================
        self.logger.info("\n" + "=" * 60)
        self.logger.info("LIMPIEZA COMPLETADA")
        self.logger.info(f"Filas totales: {len(df)}")
        self.logger.info(f"Columnas totales: {len(df.columns)}")
        self.logger.info("=" * 60)
        
        return df