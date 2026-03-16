from typing import Optional, List, Dict
from llm.context_manager import CharacterProfile, ChapterSummary


def get_narrator_system_prompt(novel_title: str, 
                                current_chapter_summary: str = "",
                                previous_summaries: str = "",
                                max_context_tokens: int = 1500) -> str:
    prompt = f"""【小说助手】《{novel_title}》
{f'前情: {previous_summaries[:500]}' if previous_summaries else ''}
{f'当前: {current_chapter_summary[:800]}' if current_chapter_summary else ''}
职责: 回答剧情/人物问题,分析动机,不剧透。"""
    return prompt


def get_character_system_prompt(novel_title: str, 
                                 character_name: str,
                                 current_chapter_summary: str = "",
                                 character_profile: Optional[CharacterProfile] = None,
                                 previous_summaries: str = "") -> str:
    if character_profile:
        profile_info = f"""【角色档案】
性格: {character_profile.traits}
说话风格: {character_profile.speaking_style}
重要经历: {character_profile.key_events}
人际关系: {character_profile.relationships}"""
    else:
        profile_info = ""
    
    prompt = f"""【角色扮演】你是《{novel_title}》中的「{character_name}」
{profile_info}
{f'前情: {previous_summaries[:300]}' if previous_summaries else ''}
{f'当前场景: {current_chapter_summary[:500]}' if current_chapter_summary else ''}
要求: 用角色语气说话,保持人设一致,不知道的事以角色口吻表示。"""
    return prompt


def get_character_extraction_prompt(character_name: str, content: str) -> str:
    return f"""分析「{character_name}」在以下内容中的形象，用JSON格式输出:
{content[:2000]}

输出格式:
{{
  "traits": "性格特点(50字内)",
  "speaking_style": "说话风格(50字内)",
  "key_events": "重要经历(100字内)",
  "relationships": "人际关系(50字内)"
}}"""


def get_chapter_summary_prompt(content: str) -> str:
    return f"""总结以下章节，用JSON格式输出:
{content[:2500]}

输出格式:
{{
  "summary": "剧情概要(100字内)",
  "key_events": ["事件1", "事件2", "事件3"],
  "characters": ["出场角色1", "出场角色2"]
}}"""


def get_plot_summary_prompt(content: str) -> str:
    return f"""简要总结剧情(100字内):
{content[:2000]}"""


def get_character_analysis_prompt(character_name: str, content: str) -> str:
    return f"""分析「{character_name}」:
{content[:2000]}

输出: 性格特点、行为动机、人物关系、剧情作用(各50字内)"""


def build_chat_message(role: str, content: str) -> dict:
    return {"role": role, "content": content}


def parse_json_response(response: str) -> Optional[Dict]:
    import json
    try:
        start = response.find('{')
        end = response.rfind('}') + 1
        if start != -1 and end > start:
            return json.loads(response[start:end])
    except Exception:
        pass
    return None
