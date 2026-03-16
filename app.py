import os
import streamlit as st
import html
from reader.parser import NovelParser
from reader.manager import ReadingManager, ChatHistoryManager
from llm.client import SiliconFlowClient
from llm.context_manager import ContextManager, TokenCounter
from llm.prompts import (
    get_narrator_system_prompt,
    get_character_system_prompt,
    get_character_extraction_prompt,
    get_chapter_summary_prompt,
    build_chat_message,
    parse_json_response
)
from utils.helpers import save_uploaded_file, get_saved_novels, load_novel_content
import config


st.set_page_config(
    page_title="智能小说阅读器",
    page_icon="📖",
    layout="wide",
    initial_sidebar_state="expanded"
)

if 'parser' not in st.session_state:
    st.session_state.parser = None
if 'novel_id' not in st.session_state:
    st.session_state.novel_id = None
if 'novel_title' not in st.session_state:
    st.session_state.novel_title = ""
if 'current_chapter' not in st.session_state:
    st.session_state.current_chapter = 0
if 'chat_messages' not in st.session_state:
    st.session_state.chat_messages = []
if 'chat_mode' not in st.session_state:
    st.session_state.chat_mode = "narrator"
if 'character_name' not in st.session_state:
    st.session_state.character_name = ""
if 'api_available' not in st.session_state:
    st.session_state.api_available = False
if 'llm_client' not in st.session_state:
    st.session_state.llm_client = SiliconFlowClient()
if 'selected_model' not in st.session_state:
    st.session_state.selected_model = config.SILICONFLOW_MODEL
if 'reading_manager' not in st.session_state:
    st.session_state.reading_manager = ReadingManager()
if 'chat_manager' not in st.session_state:
    st.session_state.chat_manager = ChatHistoryManager()
if 'context_manager' not in st.session_state:
    st.session_state.context_manager = ContextManager()
if 'font_size' not in st.session_state:
    st.session_state.font_size = 18
if 'theme' not in st.session_state:
    st.session_state.theme = "light"


def check_api_status():
    with st.spinner("检测API连接状态..."):
        st.session_state.api_available = st.session_state.llm_client.check_availability()


def load_novel_from_file(novel_id: str, display_name: str):
    content = load_novel_content(novel_id)
    if content:
        parser = NovelParser()
        if parser.parse_file(content.encode('utf-8'), display_name):
            st.session_state.parser = parser
            st.session_state.novel_id = novel_id
            st.session_state.novel_title = display_name
            
            progress = st.session_state.reading_manager.get_reading_progress(novel_id)
            if progress:
                st.session_state.current_chapter = progress.current_chapter
            else:
                st.session_state.current_chapter = 0
            
            st.session_state.chat_messages = st.session_state.chat_manager.load_chat_history(novel_id)
            st.session_state.context_manager.load_cache(novel_id)
            return True
    return False


def display_reader():
    parser = st.session_state.parser
    if not parser:
        st.markdown("""
        ## 📖 欢迎使用智能小说阅读器
        
        ### 使用方法：
        1. 点击左侧边栏「上传小说」上传TXT或PDF文件
        2. 从「文件列表」中选择要阅读的小说
        
        ### 功能特色：
        - 📚 自动识别章节
        - 💾 阅读进度自动保存
        - 🤖 AI剧情问答（需配置API）
        - 💬 角色扮演聊天（需配置API）
        
        ---
        
        **提示**：在项目根目录创建 `.env` 文件并配置 `SILICONFLOW_API_KEY` 以启用AI功能。
        """)
        return

    st.title(f"📚 {parser.title}")
    
    col1, col2, col3 = st.columns([1, 3, 1])
    
    with col1:
        if st.button("⬅️ 上一章", disabled=st.session_state.current_chapter <= 0):
            st.session_state.current_chapter -= 1
            save_progress()
            st.rerun()
    
    with col2:
        chapter_options = [f"第{i+1}章: {ch.title}" for i, ch in enumerate(parser.chapters)]
        selected_idx = st.selectbox(
            "选择章节",
            range(len(chapter_options)),
            format_func=lambda x: chapter_options[x],
            index=st.session_state.current_chapter
        )
        if selected_idx != st.session_state.current_chapter:
            st.session_state.current_chapter = selected_idx
            save_progress()
            st.rerun()
    
    with col3:
        if st.button("➡️ 下一章", disabled=st.session_state.current_chapter >= parser.get_chapter_count() - 1):
            st.session_state.current_chapter += 1
            save_progress()
            st.rerun()

    chapter = parser.get_chapter(st.session_state.current_chapter)
    if chapter:
        st.markdown(f"### {chapter.title}")
        
        st.text_area(
            "",
            value=chapter.content,
            height=600,
            key=f"chapter_{st.session_state.current_chapter}",
            label_visibility="collapsed"
        )
        
        st.markdown(f"""
        <div style="text-align: center; color: #888; margin-top: 20px;">
            第 {st.session_state.current_chapter + 1} / {parser.get_chapter_count()} 章
        </div>
        """, unsafe_allow_html=True)


def save_progress():
    if st.session_state.parser and st.session_state.novel_id:
        st.session_state.reading_manager.save_reading_progress(
            st.session_state.novel_id,
            st.session_state.novel_title,
            st.session_state.novel_title,
            st.session_state.current_chapter,
            0,
            st.session_state.parser.get_chapter_count()
        )


def summarize_chapter(content: str) -> str:
    from llm.context_manager import ChapterSummary
    
    prompt = get_chapter_summary_prompt(content)
    response = st.session_state.llm_client.chat([{"role": "user", "content": prompt}])
    
    if response:
        parsed = parse_json_response(response)
        if parsed:
            summary = ChapterSummary(
                chapter_num=st.session_state.current_chapter,
                summary=parsed.get("summary", ""),
                key_events=parsed.get("key_events", []),
                characters_mentioned=parsed.get("characters", [])
            )
            st.session_state.context_manager.update_chapter_summary(
                st.session_state.current_chapter, summary
            )
            if st.session_state.novel_id:
                st.session_state.context_manager.save_cache(st.session_state.novel_id)
            return summary.summary
    
    return content[:300]


def extract_character_profile():
    from llm.context_manager import CharacterProfile
    
    if not st.session_state.character_name or not st.session_state.parser:
        return
    
    all_content = ""
    for i in range(min(5, st.session_state.parser.get_chapter_count())):
        chapter = st.session_state.parser.get_chapter(i)
        if chapter:
            all_content += chapter.content + "\n"
    
    prompt = get_character_extraction_prompt(st.session_state.character_name, all_content)
    response = st.session_state.llm_client.chat([{"role": "user", "content": prompt}])
    
    if response:
        parsed = parse_json_response(response)
        if parsed:
            profile = CharacterProfile(
                name=st.session_state.character_name,
                traits=parsed.get("traits", ""),
                speaking_style=parsed.get("speaking_style", ""),
                key_events=parsed.get("key_events", ""),
                relationships=parsed.get("relationships", ""),
                last_updated_chapter=st.session_state.current_chapter
            )
            st.session_state.context_manager.update_character_profile(
                st.session_state.character_name, profile
            )
            if st.session_state.novel_id:
                st.session_state.context_manager.save_cache(st.session_state.novel_id)
            st.success(f"✅ 已提取「{st.session_state.character_name}」的角色特质")


def display_chat_sidebar():
    if not st.session_state.api_available:
        st.sidebar.markdown("""
        ### ⚠️ AI功能不可用
        
        API连接失败，请检查：
        1. 是否已配置 `.env` 文件
        2. API密钥是否正确
        3. 网络连接是否正常
        
        阅读功能可正常使用。
        """)
        return

    if not st.session_state.parser:
        st.sidebar.markdown("### 💬 AI助手\n\n请先加载小说以使用AI功能")
        return

    st.sidebar.markdown("### 💬 AI助手")
    
    stats = st.session_state.llm_client.get_usage_stats()
    st.sidebar.caption(f"📊 Token使用: {stats['total_tokens']:,} | 请求: {stats['request_count']}")
    
    mode = st.sidebar.radio(
        "对话模式",
        ["📖 剧情问答", "🎭 角色扮演"],
        key="chat_mode_radio"
    )
    
    if "角色扮演" in mode:
        st.session_state.chat_mode = "character"
        st.session_state.character_name = st.sidebar.text_input(
            "角色名称",
            value=st.session_state.character_name,
            placeholder="输入要扮演的角色名"
        )
        
        if st.session_state.character_name and st.session_state.novel_id:
            profile = st.session_state.context_manager.get_character_profile(
                st.session_state.character_name
            )
            if profile:
                st.sidebar.caption(f"✅ 角色档案已缓存")
            elif st.sidebar.button("🔍 提取角色特质"):
                extract_character_profile()
    else:
        st.session_state.chat_mode = "narrator"

    if st.sidebar.button("🗑️ 清空对话"):
        st.session_state.chat_messages = []
        if st.session_state.novel_id:
            st.session_state.chat_manager.clear_chat_history(st.session_state.novel_id)
        st.rerun()

    for msg in st.session_state.chat_messages:
        with st.sidebar.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.sidebar.chat_input("输入消息..."):
        st.session_state.chat_messages.append(build_chat_message("user", prompt))
        
        with st.sidebar.chat_message("user"):
            st.markdown(prompt)
        
        with st.sidebar.chat_message("assistant"):
            with st.spinner("思考中..."):
                chapter = st.session_state.parser.get_chapter(st.session_state.current_chapter)
                chapter_content = chapter.content if chapter else ""
                
                chapter_summary = st.session_state.context_manager.get_chapter_summary(
                    st.session_state.current_chapter
                )
                
                if not chapter_summary and chapter_content:
                    chapter_summary_text = summarize_chapter(chapter_content)
                elif chapter_summary:
                    chapter_summary_text = chapter_summary.summary
                else:
                    chapter_summary_text = ""
                
                previous_summaries = st.session_state.context_manager.get_compact_context(
                    st.session_state.current_chapter, max_chapters_back=3
                )
                
                if st.session_state.chat_mode == "character" and st.session_state.character_name:
                    profile = st.session_state.context_manager.get_character_profile(
                        st.session_state.character_name
                    )
                    system_prompt = get_character_system_prompt(
                        st.session_state.novel_title,
                        st.session_state.character_name,
                        chapter_summary_text,
                        profile,
                        previous_summaries
                    )
                else:
                    system_prompt = get_narrator_system_prompt(
                        st.session_state.novel_title,
                        chapter_summary_text,
                        previous_summaries
                    )
                
                history_for_api = [
                    {"role": m["role"], "content": m["content"]} 
                    for m in st.session_state.chat_messages[:-1]
                ]
                
                input_tokens = TokenCounter.estimate_messages_tokens(
                    [{"role": "system", "content": system_prompt}] + history_for_api + 
                    [{"role": "user", "content": prompt}]
                )
                
                response = st.session_state.llm_client.chat_with_context(
                    system_prompt,
                    prompt,
                    history_for_api
                )
                
                if response:
                    st.markdown(response)
                    st.session_state.chat_messages.append(build_chat_message("assistant", response))
                    
                    if st.session_state.novel_id:
                        st.session_state.chat_manager.save_chat_history(
                            st.session_state.novel_id,
                            st.session_state.chat_messages
                        )
                else:
                    st.error("AI响应失败，请稍后重试")


def main():
    st.sidebar.title("📖 智能小说阅读器")
    
    if st.sidebar.button("🔄 检测API状态"):
        check_api_status()
    
    if not st.session_state.api_available:
        if st.session_state.llm_client.api_key and st.session_state.llm_client.api_key != "your_api_key_here":
            check_api_status()
    
    if st.session_state.api_available:
        st.sidebar.success("✅ API已连接")
    else:
        st.sidebar.warning("⚠️ API未连接")
    
    st.sidebar.divider()
    
    with st.sidebar.expander("🤖 模型设置"):
        selected_model = st.selectbox(
            "选择AI模型",
            config.AVAILABLE_MODELS,
            index=config.AVAILABLE_MODELS.index(st.session_state.selected_model) if st.session_state.selected_model in config.AVAILABLE_MODELS else 0,
            key="model_selector"
        )
        if selected_model != st.session_state.selected_model:
            st.session_state.selected_model = selected_model
            st.session_state.llm_client.model = selected_model
            st.rerun()
    
    st.sidebar.divider()
    
    with st.sidebar.expander("📤 上传小说"):
        uploaded_file = st.file_uploader("选择文件 (TXT/PDF)", type=['txt', 'pdf'])
        if uploaded_file:
            novel_id, filename, error = save_uploaded_file(uploaded_file.read(), uploaded_file.name)
            if error:
                st.error(error)
            else:
                st.success(f"已保存: {filename}")
                st.rerun()
    
    with st.sidebar.expander("📁 文件列表"):
        novels = get_saved_novels()
        if novels:
            for novel in novels:
                col1, col2 = st.columns([4, 1])
                with col1:
                    display_name = novel['filename'].replace('.txt', '')
                    if st.button(f"📖 {display_name}", key=f"read_{novel['id']}"):
                        if load_novel_from_file(novel['id'], display_name):
                            st.rerun()
                with col2:
                    st.caption(novel['preview'][:20])
        else:
            st.info("暂无文件，请上传")
    
    st.sidebar.divider()
    
    with st.sidebar.expander("⚙️ 阅读设置"):
        st.session_state.font_size = st.slider("字体大小", 12, 28, st.session_state.font_size)
        st.session_state.theme = st.selectbox(
            "阅读主题",
            ["light", "sepia", "dark"],
            format_func=lambda x: {"light": "☀️ 浅色", "sepia": "📜 护眼", "dark": "🌙 深色"}[x]
        )
    
    st.sidebar.divider()
    
    display_chat_sidebar()
    
    display_reader()


if __name__ == "__main__":
    main()
