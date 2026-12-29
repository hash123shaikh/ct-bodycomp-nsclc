"""ctbodycomp: automated chest CT body composition, bone and emphysema measurements, and the fixed Lung1 model."""
from .model import MARKERS, load_model, prepare, score

__version__ = "1.1.0"
__all__ = ["MARKERS", "load_model", "prepare", "score", "__version__"]
