"""
Módulo de limpiadores de archivos.

Este módulo contiene todos los limpiadores específicos para cada tipo de carrier.
"""

from cleaners.base import BaseFileCleaner
from cleaners.molina import MolinaCleaner
from cleaners.cigna import CignaCleaner
from cleaners.united import UnitedCleaner
from cleaners.community import CommunityCleaner
from cleaners.aetna import AetnaCleaner
from cleaners.ambetter import AmbetterCleaner
from cleaners.floridablue import FloridaBlueCleaner
from cleaners.amerihealth import AmeriHealthCleaner
# A medida que crees más limpiadores, impórtalos aquí
# from cleaners.carrier_a import CarrierACleaner
# from cleaners.carrier_b import CarrierBCleaner
# ...

__all__ = [
    'BaseFileCleaner',
    'CarrierExampleCleaner',
    'MolinaCleaner',
    'CignaCleaner',
    'UnitedCleaner',
    'CommunityCleaner',
    'AetnaCleaner',
    'AmbetterCleaner',
    'FloridaBlueCleaner',
    'AmeriHealthCleaner'
    # 'CarrierBCleaner',
    # ...
]