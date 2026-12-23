"""Persistent high-score storage using a local JSON file."""

import json
from pathlib import Path


class ScoreManager:
    """Loads, tracks, and saves the player's highest score."""

    def __init__(self, filename: str = "highscore.json") -> None:
        base_dir = Path(__file__).resolve().parent
        self.filepath = base_dir / filename
        self.high_score = self._load_high_score()

    def _load_high_score(self) -> int:
        """Read the saved high score safely, defaulting to 0 on error."""
        if not self.filepath.exists():
            return 0
        try:
            data = json.loads(self.filepath.read_text(encoding="utf-8"))
            value = int(data.get("high_score", 0))
            return max(0, value)
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return 0

    def update(self, score: int) -> bool:
        """Update and persist high score if score beats the record.

        Returns True when a new high score is set.
        """
        if score > self.high_score:
            self.high_score = score
            self._save_high_score()
            return True
        return False

    def _save_high_score(self) -> None:
        """Write the current high score to disk."""
        payload = {"high_score": self.high_score}
        try:
            self.filepath.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            # Keep the game running even if the filesystem is read-only.
            pass
