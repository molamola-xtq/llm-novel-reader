import hashlib
import os
import config


def generate_novel_id(filename: str) -> str:
    return hashlib.md5(filename.encode()).hexdigest()[:12]


def get_file_extension(filename: str) -> str:
    return os.path.splitext(filename)[1].lower()


def pdf_to_text(file_content: bytes) -> str:
    try:
        try:
            import fitz
        except ImportError:
            import pymupdf as fitz
        
        import io
        
        pdf_document = fitz.open(stream=io.BytesIO(file_content), filetype="pdf")
        
        if len(pdf_document) == 0:
            print("PDF文件为空")
            return ""
        
        text_parts = []
        
        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            
            try:
                text = page.get_text("text")
                
                if not text or len(text.strip()) < 10:
                    text = page.get_text("blocks")
                
                if not text or len(text.strip()) < 10:
                    text = page.get_text("words")
                
                if not text or len(text.strip()) < 10:
                    text = page.get_text("html")
                    import re
                    text = re.sub(r'<[^>]+>', '', text)
                
                if text and text.strip():
                    text_parts.append(text)
            except Exception as e:
                print(f"第{page_num}页解析失败: {e}")
                continue
        
        pdf_document.close()
        
        full_text = '\n\n'.join(text_parts)
        
        if len(full_text.strip()) < 50:
            print(f"提取的文本太短: {len(full_text)} 字符")
            return ""
        
        print(f"PDF解析成功: {len(text_parts)}页, {len(full_text)}字符")
        return full_text
        
    except Exception as e:
        print(f"PDF解析错误: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return ""


def save_uploaded_file(file_content: bytes, filename: str) -> tuple:
    ext = get_file_extension(filename)
    base_name = os.path.splitext(filename)[0]
    
    if ext == '.pdf':
        text_content = pdf_to_text(file_content)
        if not text_content:
            return None, None, "PDF解析失败，无法提取文本内容"
        txt_filename = base_name + '.txt'
        novel_id = generate_novel_id(txt_filename)
        file_path = os.path.join(config.NOVELS_DIR, f"{novel_id}.txt")
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(text_content)
        return novel_id, txt_filename, None
    else:
        novel_id = generate_novel_id(filename)
        file_path = os.path.join(config.NOVELS_DIR, f"{novel_id}.txt")
        try:
            text_content = file_content.decode('utf-8')
        except UnicodeDecodeError:
            try:
                text_content = file_content.decode('gbk')
            except UnicodeDecodeError:
                try:
                    text_content = file_content.decode('gb2312')
                except UnicodeDecodeError:
                    return None, None, "无法识别文件编码"
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(text_content)
        return novel_id, filename, None


def get_saved_novels() -> list:
    novels = []
    if os.path.exists(config.NOVELS_DIR):
        for filename in os.listdir(config.NOVELS_DIR):
            if filename.endswith('.txt'):
                novel_id = os.path.splitext(filename)[0]
                file_path = os.path.join(config.NOVELS_DIR, filename)
                with open(file_path, 'r', encoding='utf-8') as f:
                    first_line = f.readline().strip()
                novels.append({
                    'id': novel_id,
                    'filename': filename,
                    'preview': first_line[:50] if first_line else "空文件"
                })
    return novels


def load_novel_content(novel_id: str) -> str:
    file_path = os.path.join(config.NOVELS_DIR, f"{novel_id}.txt")
    if os.path.exists(file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    return ""
