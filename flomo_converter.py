"""
Flomo to Obsidian 转换器核心模块
"""
import os
import re
import zipfile
import shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Tuple, Set
from bs4 import BeautifulSoup
from dateutil import parser as date_parser


class FlomoNote:
    """代表一条 Flomo 笔记"""
    def __init__(self, time_str: str, content: str, files: List[str]):
        self.time = self._parse_time(time_str)
        self.raw_content = content
        self.files = files
        self.tags = self._extract_tags()
        self.links = self._extract_links()
        
    def _parse_time(self, time_str: str) -> datetime:
        """解析时间字符串并转换为东八区时间"""
        # 解析时间
        dt = date_parser.parse(time_str)
        
        # 如果时间没有时区信息，假设为东八区
        if dt.tzinfo is None:
            # 设置为东八区时间
            tz_cn = timezone(timedelta(hours=8))
            dt = dt.replace(tzinfo=tz_cn)
        else:
            # 如果有时区信息，转换为东八区
            tz_cn = timezone(timedelta(hours=8))
            dt = dt.astimezone(tz_cn)
        
        return dt
    
    def _extract_tags(self) -> Set[str]:
        """提取标签"""
        # 匹配 #tag 或 #area/tag/subtag 格式
        tag_pattern = r'#[a-zA-Z0-9\u4e00-\u9fa5/_-]+'
        tags = re.findall(tag_pattern, self.raw_content)
        return set(tags)
    
    def _extract_links(self) -> Set[str]:
        """提取双链"""
        # 匹配 [[link]] 格式
        link_pattern = r'\[\[([^\]]+)\]\]'
        links = re.findall(link_pattern, self.raw_content)
        return set(links)
    
    def to_obsidian_content(self, media_folder: str = "attachments", 
                           include_images: bool = True,
                           include_audio: bool = False,
                           use_standard_markdown: bool = False) -> str:
        """转换为 Obsidian 格式的内容
        
        Args:
            media_folder: 媒体文件存放文件夹
            include_images: 是否包含图片
            include_audio: 是否包含音频
            use_standard_markdown: 是否使用标准 Markdown 格式（用于单文件导出）
        """
        # 先使用 BeautifulSoup 解析
        soup = BeautifulSoup(self.raw_content, 'html.parser')
        
        # 处理图片和音频文件的函数
        def replace_media_files(text):
            for file_path in self.files:
                file_name = os.path.basename(file_path)
                if file_path.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp')):
                    # 图片: 根据格式选择
                    if use_standard_markdown:
                        # 标准 Markdown 格式
                        markdown_path = f"![]({media_folder}/{file_name})"
                    else:
                        # Obsidian 格式
                        markdown_path = f"![[{media_folder}/{file_name}]]"
                    text = text.replace(f'<img src="{file_path}" />', markdown_path)
                elif file_path.lower().endswith(('.m4a', '.mp3', '.wav')):
                    # 音频: 转换为链接格式
                    if use_standard_markdown:
                        # 标准 Markdown 格式（音频作为链接）
                        markdown_path = f"[{file_name}]({media_folder}/{file_name})"
                    else:
                        # Obsidian 格式
                        markdown_path = f"[[{media_folder}/{file_name}]]"
                    text = text.replace(f'<img src="{file_path}" />', markdown_path)
            return text
        
        # 转换为 Markdown
        def html_to_markdown(element):
            if isinstance(element, str):
                return element
            
            if element.name == 'p':
                return ''.join(html_to_markdown(child) for child in element.children) + '\n\n'
            
            elif element.name == 'strong':
                return f"**{element.get_text()}**"
            
            elif element.name == 'em':
                return f"*{element.get_text()}*"
            
            elif element.name == 'br':
                return '\n'
            
            elif element.name == 'ol':
                items = []
                for i, li in enumerate(element.find_all('li', recursive=False), 1):
                    item_content = process_list_item(li, is_ordered=True, order_num=i)
                    items.append(item_content)
                return '\n'.join(items) + '\n\n'
            
            elif element.name == 'ul':
                items = []
                for li in element.find_all('li', recursive=False):
                    item_content = process_list_item(li, is_ordered=False)
                    items.append(item_content)
                return '\n'.join(items) + '\n\n'
            
            elif element.name == 'li':
                # 这种情况应该不会发生，因为 li 由父列表处理
                return element.get_text()
            
            elif element.name == 'div' and 'content' in element.get('class', []):
                # 处理内容 div
                return ''.join(html_to_markdown(child) for child in element.children)
            
            else:
                # 递归处理子元素
                return ''.join(html_to_markdown(child) for child in element.children)
        
        def process_list_item(li, is_ordered=False, order_num=1, level=0):
            """处理列表项，支持嵌套"""
            indent = '  ' * level
            prefix = f"{order_num}. " if is_ordered else "- "
            
            # 获取列表项的直接文本内容
            direct_text = []
            nested_lists = []
            
            for child in li.children:
                if child.name in ['ul', 'ol']:
                    nested_lists.append(child)
                elif child.name == 'p':
                    direct_text.append(child.get_text().strip())
                elif isinstance(child, str) and child.strip():
                    direct_text.append(child.strip())
                elif hasattr(child, 'get_text'):
                    text = child.get_text().strip()
                    if text:
                        direct_text.append(text)
            
            # 组合直接文本
            item_text = ' '.join(direct_text)
            result = f"{indent}{prefix}{item_text}"
            
            # 处理嵌套列表
            for nested_list in nested_lists:
                if nested_list.name == 'ul':
                    for nested_li in nested_list.find_all('li', recursive=False):
                        nested_content = process_list_item(nested_li, is_ordered=False, level=level+1)
                        result += f"\n{nested_content}"
                elif nested_list.name == 'ol':
                    for j, nested_li in enumerate(nested_list.find_all('li', recursive=False), 1):
                        nested_content = process_list_item(nested_li, is_ordered=True, order_num=j, level=level+1)
                        result += f"\n{nested_content}"
            
            return result
        
        # 开始转换
        markdown_content = html_to_markdown(soup)
        
        # 处理媒体文件
        markdown_content = replace_media_files(markdown_content)
        
        # 如果有文件但没有被替换（可能是因为文件在 files div 中），则添加到末尾
        if self.files:
            media_links = []
            for file_path in self.files:
                file_name = os.path.basename(file_path)
                if file_path.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp')) and include_images:
                    if use_standard_markdown:
                        media_links.append(f"![]({media_folder}/{file_name})")
                    else:
                        media_links.append(f"![[{media_folder}/{file_name}]]")
                elif file_path.lower().endswith(('.m4a', '.mp3', '.wav')) and include_audio:
                    if use_standard_markdown:
                        media_links.append(f"[{file_name}]({media_folder}/{file_name})")
                    else:
                        media_links.append(f"[[{media_folder}/{file_name}]]")
            
            if media_links and not any(link in markdown_content for link in media_links):
                markdown_content += "\n\n" + "\n".join(media_links)
        
        # 清理多余的空行
        markdown_content = re.sub(r'\n{3,}', '\n\n', markdown_content)
        
        return markdown_content.strip()
    
    def get_obsidian_filename(self) -> str:
        """生成 Obsidian 文件名"""
        # 使用时间戳作为文件名，确保唯一性
        timestamp = self.time.strftime("%Y%m%d_%H%M%S")
        
        # 尝试从内容中提取标题（第一行非空内容）
        lines = self.raw_content.strip().split('\n')
        for line in lines:
            clean_line = BeautifulSoup(line, 'html.parser').get_text().strip()
            if clean_line and not clean_line.startswith('#'):
                # 清理文件名中的非法字符
                title = re.sub(r'[<>:"/\\|?*]', '', clean_line)[:50]  # 限制长度
                return f"{timestamp}_{title}.md"
        
        return f"{timestamp}.md"


class FlomoToObsidianConverter:
    """Flomo 到 Obsidian 的转换器"""
    
    def __init__(self):
        self.notes: List[FlomoNote] = []
        self.media_files: Dict[str, bytes] = {}
        
    def notes_to_single_markdown(self, notes: List[FlomoNote], 
                               include_tags: bool = True,
                               extra_tags: List[str] = None,
                               include_images: bool = True,
                               include_audio: bool = False) -> str:
        """将多条笔记转换为单个 Markdown 文件"""
        markdown_parts = []
        
        # 添加文件头
        markdown_parts.append("# Flomo 笔记导出\n")
        # 使用东八区时间
        tz_cn = timezone(timedelta(hours=8))
        export_time = datetime.now(tz_cn).strftime('%Y-%m-%d %H:%M:%S')
        markdown_parts.append(f"导出时间：{export_time}\n")
        markdown_parts.append(f"总计笔记：{len(notes)} 条\n")
        
        # 移除标签汇总部分
        markdown_parts.append("\n---\n")
        
        # 按时间倒序排列笔记（最新的在前）
        sorted_notes = sorted(notes, key=lambda x: x.time, reverse=True)
        
        # 转换每条笔记
        for i, note in enumerate(sorted_notes):
            # 添加笔记头部
            markdown_parts.append(f"\n## {note.time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 移除笔记前的标签展示
            markdown_parts.append("\n")
            
            # 添加笔记内容（使用标准 Markdown 格式）
            content = note.to_obsidian_content("attachments", include_images, include_audio, use_standard_markdown=True)
            markdown_parts.append(content)
            
            # 添加分隔线（除了最后一条）
            if i < len(sorted_notes) - 1:
                markdown_parts.append("\n\n---")
        
        return '\n'.join(markdown_parts)
        
    def parse_flomo_html(self, html_content: str) -> List[FlomoNote]:
        """解析 Flomo HTML 文件"""
        soup = BeautifulSoup(html_content, 'html.parser')
        notes = []
        
        # 查找所有笔记
        memo_divs = soup.find_all('div', class_='memo')
        
        for memo in memo_divs:
            # 提取时间
            time_div = memo.find('div', class_='time')
            time_str = time_div.text.strip() if time_div else ""
            
            # 提取内容
            content_div = memo.find('div', class_='content')
            content = str(content_div) if content_div else ""
            
            # 提取文件
            files = []
            files_div = memo.find('div', class_='files')
            if files_div:
                imgs = files_div.find_all('img')
                files = [img.get('src', '') for img in imgs if img.get('src')]
            
            if time_str and content:
                note = FlomoNote(time_str, content, files)
                notes.append(note)
        
        return notes
    
    def convert_from_zip(self, zip_path: str, output_dir: str, 
                        include_tags: bool = True,
                        extra_tags: List[str] = None,
                        include_images: bool = True,
                        include_audio: bool = False,
                        selected_indices: List[int] = None,
                        export_format: str = "obsidian",  # "obsidian" or "single"
                        progress_callback=None) -> Tuple[str, int]:
        """从 ZIP 文件转换"""
        temp_dir = Path("temp_flomo_extract")
        
        try:
            # 清理临时目录
            if temp_dir.exists():
                shutil.rmtree(temp_dir)
            temp_dir.mkdir()
            
            # 解压文件
            with zipfile.ZipFile(zip_path, 'r') as zip_file:
                zip_file.extractall(temp_dir)
            
            # 查找 HTML 文件
            html_files = list(temp_dir.rglob("*.html"))
            if not html_files:
                raise ValueError("未找到 Flomo 导出的 HTML 文件")
            
            # 读取主 HTML 文件
            main_html = html_files[0]
            with open(main_html, 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            # 解析笔记
            self.notes = self.parse_flomo_html(html_content)
            
            # 如果指定了选择的笔记索引，则只保留选中的笔记
            if selected_indices is not None:
                self.notes = [self.notes[i] for i in selected_indices if i < len(self.notes)]
            
            total_notes = len(self.notes)
            
            if progress_callback:
                progress_callback(0.2, f"已解析 {total_notes} 条笔记")
            
            # 创建输出目录
            output_path = Path(output_dir)
            output_path.mkdir(exist_ok=True)
            
            # 根据导出格式处理
            if export_format == "single":
                # 单文件导出模式
                if progress_callback:
                    progress_callback(0.5, "正在生成单个 Markdown 文件...")
                
                # 生成单个 Markdown 文件内容
                markdown_content = self.notes_to_single_markdown(
                    self.notes, 
                    include_tags, 
                    extra_tags, 
                    include_images, 
                    include_audio
                )
                
                # 写入文件（使用东八区时间）
                tz_cn = timezone(timedelta(hours=8))
                timestamp = datetime.now(tz_cn).strftime('%Y%m%d_%H%M%S')
                single_file_path = output_path / f"flomo_export_{timestamp}.md"
                with open(single_file_path, 'w', encoding='utf-8') as f:
                    f.write(markdown_content)
                
                # 如果需要复制媒体文件
                if (include_images or include_audio):
                    # 检查是否有需要复制的文件
                    files_to_copy = []
                    for note in self.notes:
                        for file_path in note.files:
                            file_name = os.path.basename(file_path)
                            is_image = file_path.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp'))
                            is_audio = file_path.lower().endswith(('.m4a', '.mp3', '.wav'))
                            
                            if (is_image and include_images) or (is_audio and include_audio):
                                files_to_copy.append(file_path)
                    
                    # 如果有文件需要复制
                    if files_to_copy:
                        attachments_dir = output_path / "attachments"
                        attachments_dir.mkdir(exist_ok=True)
                        
                        # 尝试从 temp_dir 的根目录查找文件
                        for file_path in files_to_copy:
                            file_name = os.path.basename(file_path)
                            
                            # 尝试多个可能的路径
                            possible_paths = [
                                temp_dir / file_path,  # 直接路径
                                temp_dir / main_html.parent / file_path,  # 相对于 HTML 文件的路径
                                temp_dir / Path(file_path).name,  # 只用文件名
                            ]
                            
                            # 递归查找文件
                            for root, dirs, files in os.walk(temp_dir):
                                if file_name in files:
                                    source_file = Path(root) / file_name
                                    if source_file.exists():
                                        dest_file = attachments_dir / file_name
                                        shutil.copy2(source_file, dest_file)
                                        break
                
            else:
                # Obsidian 格式（原有逻辑）
                # 创建附件目录
                attachments_dir = output_path / "attachments"
                attachments_dir.mkdir(exist_ok=True)
                
                # 复制媒体文件
                file_dir = temp_dir / main_html.parent / "file"
                if file_dir.exists() and (include_images or include_audio):
                    for i, note in enumerate(self.notes):
                        if progress_callback:
                            progress = 0.2 + (0.4 * i / total_notes)
                            progress_callback(progress, f"处理媒体文件 {i+1}/{total_notes}")
                        
                        for file_path in note.files:
                            file_name = os.path.basename(file_path)
                            is_image = file_path.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp'))
                            is_audio = file_path.lower().endswith(('.m4a', '.mp3', '.wav'))
                            
                            if (is_image and include_images) or (is_audio and include_audio):
                                source_file = temp_dir / main_html.parent / file_path
                                if source_file.exists():
                                    dest_file = attachments_dir / file_name
                                    shutil.copy2(source_file, dest_file)
                
                # 转换笔记为 Markdown
                for i, note in enumerate(self.notes):
                    if progress_callback:
                        progress = 0.6 + (0.4 * i / total_notes)
                        progress_callback(progress, f"转换笔记 {i+1}/{total_notes}")
                    
                    # 生成内容
                    content = note.to_obsidian_content("attachments", include_images, include_audio)
                    
                    # 添加元数据
                    metadata = f"---\n"
                    metadata += f"date: {note.time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                    
                    # 处理标签
                    all_tags = set()
                    if include_tags and note.tags:
                        all_tags.update(note.tags)
                    if extra_tags:
                        # 确保额外标签带有 # 前缀
                        formatted_extra_tags = [tag if tag.startswith('#') else f'#{tag}' for tag in extra_tags]
                        all_tags.update(formatted_extra_tags)
                    
                    if all_tags:
                        metadata += f"tags: [{', '.join(sorted(all_tags))}]\n"
                    
                    metadata += f"---\n\n"
                    
                    full_content = metadata + content
                    
                    # 写入文件
                    filename = note.get_obsidian_filename()
                    file_path = output_path / filename
                    
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(full_content)
            
            # 创建 ZIP 文件
            if progress_callback:
                progress_callback(0.95, "打包文件...")
            
            output_zip = f"{output_dir}.zip"
            with zipfile.ZipFile(output_zip, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(output_dir):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, os.path.dirname(output_dir))
                        zipf.write(file_path, arcname)
            
            if progress_callback:
                progress_callback(1.0, "转换完成！")
            
            return output_zip, total_notes
            
        finally:
            # 清理临时文件
            if temp_dir.exists():
                shutil.rmtree(temp_dir)
            if os.path.exists(output_dir):
                shutil.rmtree(output_dir)
