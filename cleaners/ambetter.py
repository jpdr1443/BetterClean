"""
Limpiador específico para archivos del carrier Ambetter.
"""

import pandas as pd
from cleaners.base import BaseFileCleaner
from typing import List


class AmbetterCleaner(BaseFileCleaner):
    """
    Limpiador para archivos del carrier Ambetter.
    
    Funcionalidad:
    - Convierte columnas numéricas a string y elimina decimales
    - Verifica que todas las columnas requeridas estén presentes
    - Agrega columnas faltantes con valores None
    - Elimina columnas extras no especificadas
    - Ordena columnas según el orden requerido
    """
    
    # Orden exacto de columnas requeridas (30 columnas)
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
    
    def clean(self) -> pd.DataFrame:
        """
        Ejecuta el proceso de limpieza: verifica, agrega y ordena columnas.
        """
        df = self.df.copy()
        
        self.logger.info("=" * 60)
        self.logger.info("INICIANDO LIMPIEZA DE ARCHIVO AMBETTER")
        self.logger.info("=" * 60)
        
        # ====================================================================
        # 1. CONVERTIR COLUMNAS NUMÉRICAS A STRING Y LIMPIAR DECIMALES
        # ====================================================================
        self.logger.info("\n1. Limpiando columnas numéricas con decimales...")
        
        # Columnas que pueden tener decimales no deseados (.0)
        numeric_to_string_cols = [
            'Broker NPN',
            'Member Phone Number',
            'Number of Members',
            'Member Responsibility',
            'Monthly Premium Amount',
            'Employer Subsidy Amount'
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
        
        # Limpiar nombres de columnas (eliminar espacios)
        df.columns = df.columns.str.strip()
        
        # Identificar columnas actuales
        current_columns = set(df.columns)
        required_columns = set(self.COLUMN_ORDER)
        
        self.logger.info(f"\nColumnas actuales: {len(current_columns)}")
        self.logger.info(f"Columnas requeridas: {len(required_columns)}")
        
        # ====================================================================
        # 2. IDENTIFICAR COLUMNAS FALTANTES Y AGREGARLAS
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
        # 3. IDENTIFICAR Y ELIMINAR COLUMNAS EXTRAS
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
        # 4. ORDENAR COLUMNAS SEGÚN ESPECIFICACIÓN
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