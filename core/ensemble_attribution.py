# =============================================================================
# ENSEMBLE ATTRIBUTION SIDE-CHANNEL
# =============================================================================
#
# Speichert per-source Wahrscheinlichkeiten fuer den Learning-Loop.
# Wenn ein Markt resolved wird, liest der Orchestrator die Attributionen
# und ruft model_weights.record_resolution() auf.
#
# Format: JSON-Dict keyed by market_id
# Cleanup: Alte Eintraege (>14 Tage) werden beim Laden entfernt.
#
# =============================================================================

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent
ATTRIBUTION_FILE = PROJECT_ROOT / "data" / "ensemble_attributions.json"

# Alte Attributionen nach 14 Tagen entfernen
MAX_AGE_DAYS = 14


def save_attribution(market_id: str, per_source_probs: Dict[str, float]) -> None:
    """Speichere per-source Wahrscheinlichkeiten fuer einen Markt."""
    data = _load_all()
    data[market_id] = {
        "per_source_probabilities": per_source_probs,
        "saved_at": datetime.now().isoformat(),
    }
    _save_all(data)


def get_attribution(market_id: str) -> Optional[Dict[str, float]]:
    """Lese per-source Wahrscheinlichkeiten fuer einen Markt."""
    data = _load_all()
    entry = data.get(market_id)
    if entry is None:
        return None
    return entry.get("per_source_probabilities")


def remove_attribution(market_id: str) -> None:
    """Entferne Attribution nach erfolgreicher Verarbeitung."""
    data = _load_all()
    if market_id in data:
        del data[market_id]
        _save_all(data)


def _load_all() -> Dict:
    """Lade alle Attributionen, entferne alte Eintraege."""
    if not ATTRIBUTION_FILE.exists():
        return {}
    try:
        with open(ATTRIBUTION_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}

    # Cleanup: Alte Eintraege entfernen
    cutoff = datetime.now() - timedelta(days=MAX_AGE_DAYS)
    cleaned = {}
    for mid, entry in data.items():
        try:
            saved = datetime.fromisoformat(entry.get("saved_at", ""))
            if saved >= cutoff:
                cleaned[mid] = entry
        except (ValueError, TypeError):
            cleaned[mid] = entry  # Behalte bei Parse-Fehler
    return cleaned


def _save_all(data: Dict) -> None:
    """Speichere alle Attributionen."""
    try:
        ATTRIBUTION_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(ATTRIBUTION_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except OSError as e:
        logger.warning(f"Attribution save failed: {e}")
