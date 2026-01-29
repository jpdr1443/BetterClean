"""
Limpiador específico para archivos Molina OKM.
"""

import csv
import pandas as pd
from cleaners.molina import MolinaCleaner


class MolinaOKMCleaner(MolinaCleaner):
    """
    Limpiador para archivos Molina OKM.
    Hereda de MolinaCleaner pero usa QUOTE_ALL para compatibilidad.
    """
    
    def save_data(self, df: pd.DataFrame) -> None:
        """
        Guarda el CSV con QUOTE_ALL para compatibilidad con archivos OKM existentes.
        """
        try:
            self.output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Usar QUOTE_ALL para archivos OKM
            df.to_csv(
                self.output_path,
                index=False,
                encoding='utf-8',
                quoting=csv.QUOTE_ALL,    # ← Con comillas en todo
                quotechar='"',
                sep=',',
                lineterminator='\n'
            )
            
            self._cleaned_rows = len(df)
            rows_removed = self._original_rows - self._cleaned_rows
            
            self.logger.info(f"✓ Archivo guardado: {self.output_path}")
            self.logger.info(f"  - Filas originales: {self._original_rows}")
            self.logger.info(f"  - Filas finales: {self._cleaned_rows}")
            
        except Exception as e:
            self.logger.error(f"✗ Error guardando archivo: {e}")
            raise