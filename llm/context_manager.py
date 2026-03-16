import json
import os
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import config


@dataclass
class CharacterProfile:
    name: str
    traits: str
    speaking_style: str
    key_events: str
    relationships: str
    last_updated_chapter: int = 0


@dataclass
class ChapterSummary:
    chapter_num: int
    summary: str
    key_events: List[str]
    characters_mentioned: List[str]


class ContextManager:
    def __init__(self):
        self.cache_dir = os.path.join(config.PROGRESS_DIR, "context_cache")
        os.makedirs(self.cache_dir, exist_ok=True)
        self.character_profiles: Dict[str, CharacterProfile] = {}
        self.chapter_summaries: Dict[str, ChapterSummary] = {}
    
    def _get_novel_cache_dir(self, novel_id: str) -> str:
        path = os.path.join(self.cache_dir, novel_id)
        os.makedirs(path, exist_ok=True)
        return path
    
    def _get_character_file(self, novel_id: str) -> str:
        return os.path.join(self._get_novel_cache_dir(novel_id), "characters.json")
    
    def _get_summary_file(self, novel_id: str) -> str:
        return os.path.join(self._get_novel_cache_dir(novel_id), "summaries.json")
    
    def load_cache(self, novel_id: str):
        char_file = self._get_character_file(novel_id)
        if os.path.exists(char_file):
            try:
                with open(char_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.character_profiles = {
                        k: CharacterProfile(**v) for k, v in data.items()
                    }
            except Exception:
                self.character_profiles = {}
        
        summary_file = self._get_summary_file(novel_id)
        if os.path.exists(summary_file):
            try:
                with open(summary_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.chapter_summaries = {
                        k: ChapterSummary(**v) for k, v in data.items()
                    }
            except Exception:
                self.chapter_summaries = {}
    
    def save_cache(self, novel_id: str):
        char_file = self._get_character_file(novel_id)
        try:
            with open(char_file, 'w', encoding='utf-8') as f:
                json.dump(
                    {k: asdict(v) for k, v in self.character_profiles.items()},
                    f, ensure_ascii=False, indent=2
                )
        except Exception:
            pass
        
        summary_file = self._get_summary_file(novel_id)
        try:
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(
                    {k: asdict(v) for k, v in self.chapter_summaries.items()},
                    f, ensure_ascii=False, indent=2
                )
        except Exception:
            pass
    
    def get_character_profile(self, character_name: str) -> Optional[CharacterProfile]:
        return self.character_profiles.get(character_name)
    
    def update_character_profile(self, character_name: str, profile: CharacterProfile):
        self.character_profiles[character_name] = profile
    
    def get_chapter_summary(self, chapter_num: int) -> Optional[ChapterSummary]:
        return self.chapter_summaries.get(str(chapter_num))
    
    def update_chapter_summary(self, chapter_num: int, summary: ChapterSummary):
        self.chapter_summaries[str(chapter_num)] = summary
    
    def get_compact_context(self, current_chapter: int, max_chapters_back: int = 5) -> str:
        summaries = []
        for i in range(max(0, current_chapter - max_chapters_back), current_chapter):
            summary = self.get_chapter_summary(i)
            if summary:
                summaries.append(f"第{i+1}章: {summary.summary}")
        return "\n".join(summaries)


class TokenCounter:
    AVG_CHARS_PER_TOKEN_CN = 1.5
    AVG_CHARS_PER_TOKEN_EN = 4
    
    @staticmethod
    def estimate_tokens(text: str) -> int:
        if not text:
            return 0
        
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        other_chars = len(text) - chinese_chars
        
        tokens = int(chinese_chars / TokenCounter.AVG_CHARS_PER_TOKEN_CN + 
                    other_chars / TokenCounter.AVG_CHARS_PER_TOKEN_EN)
        return max(tokens, 1)
    
    @staticmethod
    def estimate_messages_tokens(messages: List[Dict[str, str]]) -> int:
        total = 0
        for msg in messages:
            total += TokenCounter.estimate_tokens(msg.get("role", ""))
            total += TokenCounter.estimate_tokens(msg.get("content", ""))
            total += 4
        return total


class HistoryCompressor:
    @staticmethod
    def compress_history(messages: List[Dict[str, str]], 
                         max_tokens: int = 1000,
                         keep_recent: int = 2) -> List[Dict[str, str]]:
        if len(messages) <= keep_recent * 2:
            return messages
        
        recent_messages = messages[-keep_recent*2:] if keep_recent > 0 else []
        old_messages = messages[:-keep_recent*2] if keep_recent > 0 else messages
        
        if not old_messages:
            return recent_messages
        
        compressed_content = []
        current_tokens = 0
        
        for msg in old_messages:
            content = msg.get("content", "")
            msg_tokens = TokenCounter.estimate_tokens(content)
            
            if current_tokens + msg_tokens <= max_tokens:
                role = "用户" if msg["role"] == "user" else "AI"
                compressed_content.append(f"[{role}]: {content[:200]}")
                current_tokens += msg_tokens
        
        if compressed_content:
            summary = "【历史对话摘要】\n" + "\n".join(compressed_content)
            return [{"role": "system", "content": summary}] + recent_messages
        
        return recent_messages
