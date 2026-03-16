import re
from typing import List, Dict, Optional
from dataclasses import dataclass
import io


@dataclass
class Chapter:
    index: int
    title: str
    content: str
    start_pos: int
    end_pos: int


class NovelParser:
    CHAPTER_PATTERNS = [
        r'^第[一二三四五六七八九十百千万零\d]+[章节回集卷部篇][\s\S]*?(?=\n|$)',
        r'^[第][\d]+[章节回集卷部篇][\s\S]*?(?=\n|$)',
        r'^Chapter\s*\d+.*$',
        r'^CHAPTER\s*\d+.*$',
    ]

    def __init__(self):
        self.chapters: List[Chapter] = []
        self.raw_content: str = ""
        self.title: str = ""

    def parse_file(self, file_content: bytes, filename: str) -> bool:
        filename_lower = filename.lower()
        if filename_lower.endswith('.pdf'):
            return self._parse_pdf(file_content, filename)
        else:
            return self._parse_txt(file_content, filename)

    def _parse_pdf(self, file_content: bytes, filename: str) -> bool:
        try:
            import fitz
            pdf_document = fitz.open(stream=file_content, filetype="pdf")
            text_parts = []
            for page_num in range(len(pdf_document)):
                page = pdf_document[page_num]
                text = page.get_text()
                if text.strip():
                    text_parts.append(text)
            pdf_document.close()
            self.raw_content = '\n\n'.join(text_parts)
            if not self.raw_content.strip():
                return False
            self.title = self._extract_title(filename)
            self._parse_chapters()
            return True
        except ImportError:
            return False
        except Exception:
            return False

    def _parse_txt(self, file_content: bytes, filename: str) -> bool:
        try:
            for encoding in ['utf-8', 'gbk', 'gb2312', 'utf-16']:
                try:
                    self.raw_content = file_content.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                return False

            self.title = self._extract_title(filename)
            self._parse_chapters()
            return True
        except Exception:
            return False

    def _extract_title(self, filename: str) -> str:
        title = re.sub(r'\.(txt|TXT|pdf|PDF)$', '', filename)
        return title

    def _parse_chapters(self):
        self.chapters = []
        lines = self.raw_content.split('\n')
        
        chapter_positions = []
        for i, line in enumerate(lines):
            stripped = line.strip()
            for pattern in self.CHAPTER_PATTERNS:
                if re.match(pattern, stripped):
                    chapter_positions.append((i, stripped))
                    break

        if not chapter_positions:
            self.chapters.append(Chapter(
                index=0,
                title="全文",
                content=self.raw_content,
                start_pos=0,
                end_pos=len(self.raw_content)
            ))
            return

        for idx, (start_line, title) in enumerate(chapter_positions):
            end_line = chapter_positions[idx + 1][0] if idx + 1 < len(chapter_positions) else len(lines)
            content = '\n'.join(lines[start_line:end_line])
            
            start_pos = sum(len(lines[i]) + 1 for i in range(start_line))
            end_pos = sum(len(lines[i]) + 1 for i in range(end_line))
            
            self.chapters.append(Chapter(
                index=idx,
                title=title.strip(),
                content=content,
                start_pos=start_pos,
                end_pos=end_pos
            ))

    def get_chapter(self, index: int) -> Optional[Chapter]:
        if 0 <= index < len(self.chapters):
            return self.chapters[index]
        return None

    def get_chapter_count(self) -> int:
        return len(self.chapters)

    def get_context_around_position(self, position: int, context_size: int = 2000) -> str:
        start = max(0, position - context_size)
        end = min(len(self.raw_content), position + context_size)
        return self.raw_content[start:end]

    def get_previous_chapters_content(self, current_index: int, max_chapters: int = 3) -> str:
        start_idx = max(0, current_index - max_chapters)
        content_parts = []
        for i in range(start_idx, current_index):
            if i < len(self.chapters):
                chapter = self.chapters[i]
                content_parts.append(f"【{chapter.title}】\n{chapter.content[:1000]}...")
        return "\n\n".join(content_parts)
