"""
Limpiador específico para archivos del carrier United.
"""

import pandas as pd
from cleaners.base import BaseFileCleaner
from typing import List


class UnitedCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier United.
    
    Funcionalidad:
    - Verifica que todas las columnas requeridas estén presentes
    - Agrega columnas faltantes con valores None
    - Elimina columnas extras no especificadas
    - Ordena columnas según el orden requerido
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
        """
        try:
            extension = self.input_path.suffix.lower()
            
            if extension == '.csv':
                self.logger.info("Cargando CSV: Saltando 2 filas de metadata")
                # Intentar diferentes encodings
                for encoding in ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']:
                    try:
                        self.df = pd.read_csv(self.input_path, encoding=encoding, skiprows=2)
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
            
            self._original_rows = len(self.df)
            self.logger.info(f"Archivo cargado: {self.input_path.name} ({self._original_rows} filas, {len(self.df.columns)} columnas)")
            return self.df
            
        except Exception as e:
            self.logger.error(f"Error cargando archivo {self.input_path.name}: {e}")
            raise
    
    def clean(self) -> pd.DataFrame:
        """
        Ejecuta el proceso de limpieza: verifica, agrega y ordena columnas.
        """
        df = self.df.copy()
        
        self.logger.info("=" * 60)
        self.logger.info("INICIANDO LIMPIEZA DE ARCHIVO UNITED")
        self.logger.info("=" * 60)
        
        # Limpiar nombres de columnas (eliminar espacios)
        df.columns = df.columns.str.strip()
        
        # Identificar columnas actuales
        current_columns = set(df.columns)
        required_columns = set(self.COLUMN_ORDER)
        
        # ====================================================================
        # 1. IDENTIFICAR COLUMNAS FALTANTES
        # ====================================================================
        missing_columns = required_columns - current_columns
        if missing_columns:
            self.logger.warning(f"Columnas FALTANTES (se agregarán con valores None): {len(missing_columns)}")
            for col in sorted(missing_columns):
                self.logger.warning(f"  - {col}")
                df[col] = None
            self.logger.info(f"✓ {len(missing_columns)} columnas agregadas")
        else:
            self.logger.info("✓ Todas las columnas requeridas están presentes")
        
        # ====================================================================
        # 2. IDENTIFICAR Y ELIMINAR COLUMNAS EXTRAS
        # ====================================================================
        extra_columns = current_columns - required_columns
        if extra_columns:
            self.logger.warning(f"Columnas EXTRAS (se eliminarán): {len(extra_columns)}")
            for col in sorted(extra_columns):
                self.logger.warning(f"  - {col}")
            df = df.drop(columns=list(extra_columns))
            self.logger.info(f"✓ {len(extra_columns)} columnas eliminadas")
        else:
            self.logger.info("✓ No hay columnas extras")
        
        # ====================================================================
        # 3. ORDENAR COLUMNAS SEGÚN ESPECIFICACIÓN
        # ====================================================================
        self.logger.info("Reordenando columnas según especificación...")
        df = df[self.COLUMN_ORDER]
        self.logger.info(f"✓ {len(self.COLUMN_ORDER)} columnas ordenadas correctamente")
        
        # ====================================================================
        # RESUMEN FINAL
        # ====================================================================
        self.logger.info("=" * 60)
        self.logger.info("LIMPIEZA COMPLETADA")
        self.logger.info(f"Filas totales: {len(df)}")
        self.logger.info(f"Columnas totales: {len(df.columns)}")
        self.logger.info("=" * 60)
        
        return df