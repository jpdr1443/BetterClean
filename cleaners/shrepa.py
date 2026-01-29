"""
Limpiador específico para archivos de Sherpa (on_ex_applications-export).
"""

import pandas as pd
import csv
from cleaners.base import BaseFileCleaner
from typing import Optional


class SherpaCleaner(BaseFileCleaner):
    """
    Limpiador para archivos de Sherpa.
    
    Transformaciones:
    - Convierte nombres (first_name, last_name, etc.) a MAYÚSCULAS
    - Agrega columna 'agent_email' basada en el agente
    - Elimina columnas 'submitting_agent_name' y 'submitting_agent_npn'
    - Reordena columnas para que 'agent_email' esté después de 'dental_premium'
    """
    
    # Mapeo de agentes a emails
    AGENT_EMAIL_MAP = {
        'Correa, Cindy': 'ccorrea@betterwase.com',
        'Legisa de Gabache, Monika': 'mlegisa@betterwase.com',
        'Blanco Delgado, Angela': 'ablanco@betterwase.com',
        'Williams, Llamar': 'lwilliams@betterwase.com',
        'Pino, Nekeshia': 'npino@betterwase.com',
        'Abad, Angel': 'aabad@betterwase.com',
        'Montalvo, Maria D': 'mmontalvo@betterwase.com',
        'Perdomo Zapata, Madelein Lissette': 'mperdomo@betterwase.com',
        # Agregar más agentes según sea necesario
    }
    
    # Email por defecto si no se encuentra el agente
    DEFAULT_EMAIL = 'info@betterwase.com'
    
    # Columnas de nombres que deben convertirse a mayúsculas
    NAME_COLUMNS = [
        'first_name',
        'last_name',
        'spouse_first_name',
        'spouse_last_name',
        'other_1_first_name',
        'other_1_last_name',
        'other_2_first_name',
        'other_2_last_name',
        'other_3_first_name',
        'other_3_last_name',
        'other_4_first_name',
        'other_4_last_name',
        'other_5_first_name',
        'other_5_last_name',
        'other_6_first_name',
        'other_6_last_name',
        'other_7_first_name',
        'other_7_last_name',
        'other_8_first_name',
        'other_8_last_name',
        'other_9_first_name',
        'other_9_last_name',
        'other_10_first_name',
        'other_10_last_name',
    ]
    
    # Columnas a eliminar
    COLUMNS_TO_REMOVE = [
        'submitting_agent_name',
        'submitting_agent_npn',
    ]
    
    def clean(self) -> pd.DataFrame:
        """
        Ejecuta el proceso de limpieza.
        
        Returns:
            DataFrame limpio
        """
        df = self.df.copy()
        
        self.logger.info("="*60)
        self.logger.info("INICIANDO LIMPIEZA DE ARCHIVO SHERPA")
        self.logger.info("="*60)
        
        # ====================================================================
        # 1. CONVERTIR NOMBRES A MAYÚSCULAS
        # ====================================================================
        self.logger.info("\n1. Convirtiendo nombres a mayúsculas...")
        
        converted_count = 0
        for col in self.NAME_COLUMNS:
            if col in df.columns:
                df[col] = df[col].apply(
                    lambda x: x.upper() if pd.notna(x) and isinstance(x, str) else x
                )
                converted_count += 1
        
        self.logger.info(f"   ✓ {converted_count} columnas convertidas a mayúsculas")
        
        # ====================================================================
        # 2. AGREGAR COLUMNA agent_email
        # ====================================================================
        self.logger.info("\n2. Agregando columna 'agent_email'...")
        
        df['agent_email'] = df['agent'].apply(
            lambda x: self.AGENT_EMAIL_MAP.get(x, self.DEFAULT_EMAIL) if pd.notna(x) else self.DEFAULT_EMAIL
        )
        
        email_counts = df['agent_email'].value_counts()
        self.logger.info(f"   ✓ Emails asignados:")
        for email, count in email_counts.head(10).items():
            self.logger.info(f"      - {email}: {count} filas")
        
        # ====================================================================
        # 3. ELIMINAR COLUMNAS NO NECESARIAS
        # ====================================================================
        self.logger.info("\n3. Eliminando columnas no necesarias...")
        
        removed_count = 0
        for col in self.COLUMNS_TO_REMOVE:
            if col in df.columns:
                df = df.drop(columns=[col])
                self.logger.info(f"   ✓ Columna '{col}' eliminada")
                removed_count += 1
        
        self.logger.info(f"   ✓ {removed_count} columnas eliminadas")
        
        # ====================================================================
        # 4. REORDENAR COLUMNAS (agent_email después de dental_premium)
        # ====================================================================
        self.logger.info("\n4. Reordenando columnas...")
        
        cols = list(df.columns)
        
        if 'agent_email' in cols:
            cols.remove('agent_email')
        
        if 'dental_premium' in cols:
            pos = cols.index('dental_premium') + 1
            cols.insert(pos, 'agent_email')
            self.logger.info(f"   ✓ 'agent_email' insertada en posición {pos + 1}")
        else:
            cols.append('agent_email')
            self.logger.info(f"   ✓ 'agent_email' agregada al final")
        
        df = df[cols]
        
        # ====================================================================
        # RESUMEN FINAL
        # ====================================================================
        self.logger.info("\n" + "="*60)
        self.logger.info("LIMPIEZA COMPLETADA")
        self.logger.info(f"Filas: {len(df)}")
        self.logger.info(f"Columnas: {len(df.columns)}")
        self.logger.info("="*60)
        
        return df