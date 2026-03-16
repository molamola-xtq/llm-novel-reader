import json
import os
from typing import Dict, Optional
from dataclasses import dataclass, asdict
import config


@dataclass
class ReadingProgress:
    novel_id: str
    novel_title: str
    filename: str
    current_chapter: int
    scroll_position: int
    total_chapters: int


class ReadingManager:
    def __init__(self):
        self.progress_file = os.path.join(config.PROGRESS_DIR, "progress.json")
        self.progress_data: Dict[str, ReadingProgress] = {}
        self._load_progress()

    def _load_progress(self):
        if os.path.exists(self.progress_file):
            try:
                with open(self.progress_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for novel_id, progress in data.items():
                        self.progress_data[novel_id] = ReadingProgress(**progress)
            except Exception:
                self.progress_data = {}

    def _save_progress(self):
        try:
            with open(self.progress_file, 'w', encoding='utf-8') as f:
                json.dump({k: asdict(v) for k, v in self.progress_data.items()}, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def save_reading_progress(self, novel_id: str, novel_title: str, filename: str,
                              current_chapter: int, scroll_position: int, total_chapters: int):
        self.progress_data[novel_id] = ReadingProgress(
            novel_id=novel_id,
            novel_title=novel_title,
            filename=filename,
            current_chapter=current_chapter,
            scroll_position=scroll_position,
            total_chapters=total_chapters
        )
        self._save_progress()

    def get_reading_progress(self, novel_id: str) -> Optional[ReadingProgress]:
        return self.progress_data.get(novel_id)

    def get_all_progress(self) -> Dict[str, ReadingProgress]:
        return self.progress_data

    def delete_progress(self, novel_id: str):
        if novel_id in self.progress_data:
            del self.progress_data[novel_id]
            self._save_progress()


class ChatHistoryManager:
    def __init__(self):
        self.history_dir = config.CHAT_HISTORY_DIR

    def _get_history_file(self, novel_id: str) -> str:
        return os.path.join(self.history_dir, f"{novel_id}_chat.json")

    def save_chat_history(self, novel_id: str, messages: list):
        try:
            with open(self._get_history_file(novel_id), 'w', encoding='utf-8') as f:
                json.dump(messages, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def load_chat_history(self, novel_id: str) -> list:
        file_path = self._get_history_file(novel_id)
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def clear_chat_history(self, novel_id: str):
        file_path = self._get_history_file(novel_id)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
