"""
Flomo 转换器 - 极简版（左右布局）
"""
import streamlit as st
import tempfile
import os
import time
import zipfile
import io
import re
from pathlib import Path
from flomo_converter import FlomoToObsidianConverter
from datetime import datetime, timezone, timedelta

# 页面配置 - 使用宽布局
st.set_page_config(
    page_title="Flomo 转换器",
    page_icon="📝",
    layout="wide"  # 使用宽布局
)

# CSS 样式 - 优化为单页显示
st.markdown("""
<style>
    /* 减少顶部空间 */
    .main {
        padding-top: 0.5rem;
    }
    
    /* 减少标题大小和间距 */
    h1 {
        color: #323232;
        text-align: center;
        font-size: 1.5rem;
        margin-bottom: 1rem;
    }
    
    /* 按钮样式 */
    .stButton>button {
        background-color: #30cf79;
        color: white;
        border: none;
        padding: 0.4rem 0.8rem;
        border-radius: 0.25rem;
        font-weight: 500;
    }
    .stButton>button:hover {
        background-color: #25a862;
    }
    
    /* 隐藏默认元素 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display:none;}
    
    /* 调整文本框高度 */
    .stTextArea textarea {
        font-size: 13px;
        line-height: 1.4;
    }
    
    /* 减少各元素间距 */
    .element-container {
        margin-bottom: 0.5rem !important;
    }
    
    /* 调整单选按钮间距 */
    div[role="radiogroup"] {
        gap: 15px;
    }
</style>
""", unsafe_allow_html=True)

# 简洁的标题
st.markdown("<h1>📝 Flomo 转换器</h1>", unsafe_allow_html=True)

# 创建左右两列布局
left_col, right_col = st.columns([1, 1.5])

# 左侧列：上传和选项
with left_col:
    # 文件上传
    uploaded_file = st.file_uploader(
        "上传 Flomo ZIP 文件",
        type=['zip'],
        help="从 Flomo 导出的 ZIP 压缩包"
    )
    
    # 导出选项 - 横排显示
    export_format = st.radio(
        "选择导出格式",
        ["markdown", "obsidian"],
        format_func=lambda x: "📝 转 Markdown" if x == "markdown" else "📁 导出 Obsidian",
        horizontal=True,
        label_visibility="collapsed"
    )
    
    # Obsidian 格式的额外选项
    if export_format == "obsidian":
        with st.expander("⚙️ Obsidian 选项", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                include_tags = st.checkbox("保留标签", value=True)
                include_images = st.checkbox("包含图片", value=True)
            with col2:
                include_audio = st.checkbox("包含音频", value=False)
                extra_tags_input = st.text_input("预置标签", value="flomo", help="逗号分隔")
                extra_tags = [tag.strip() for tag in extra_tags_input.split(',') if tag.strip()] if extra_tags_input else []
    else:
        # Markdown 默认设置
        include_tags = True
        include_images = True
        include_audio = False
        extra_tags = []
    
    # 处理状态显示区
    status_container = st.container()

# 右侧列：结果显示
with right_col:
    result_container = st.container()

# 处理上传的文件
if uploaded_file is not None:
    with status_container:
        with st.spinner("转换中..."):
            try:
                # 保存上传的文件
                with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as tmp_file:
                    tmp_file.write(uploaded_file.getvalue())
                    temp_zip_path = tmp_file.name
                
                # 创建临时输出目录
                with tempfile.TemporaryDirectory() as temp_dir:
                    output_dir = os.path.join(temp_dir, "export_output")
                    
                    # 创建转换器
                    converter = FlomoToObsidianConverter()
                    
                    # 执行转换
                    export_format_type = "single" if export_format == "markdown" else "obsidian"
                    
                    output_zip, note_count = converter.convert_from_zip(
                        temp_zip_path, 
                        output_dir,
                        include_tags=include_tags,
                        extra_tags=extra_tags,
                        include_images=include_images,
                        include_audio=include_audio,
                        export_format=export_format_type
                    )
                    
                    # 读取生成的 ZIP 文件
                    with open(output_zip, 'rb') as f:
                        zip_data = f.read()
                    
                    # 清理临时文件
                    os.unlink(temp_zip_path)
                    os.unlink(output_zip)
                    
                    # 显示成功消息
                    st.success(f"✅ 成功转换 {note_count} 条笔记")
                    
                    # 在右侧显示结果
                    with result_container:
                        if export_format == "markdown":
                            # Markdown 格式处理
                            markdown_content = None
                            has_images = False
                            
                            # 从 ZIP 中提取内容和检查是否有图片
                            with zipfile.ZipFile(io.BytesIO(zip_data), 'r') as zf:
                                file_list = zf.namelist()
                                for file_name in file_list:
                                    if file_name.endswith('.md'):
                                        with zf.open(file_name) as md_file:
                                            markdown_content = md_file.read().decode('utf-8')
                                    # 检查是否有附件目录或图片文件
                                    elif 'attachments/' in file_name or any(file_name.lower().endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.svg', '.webp', '.m4a', '.mp3', '.wav']):
                                        if any(file_name.lower().endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.svg', '.webp']):
                                            has_images = True
                            
                            if markdown_content:
                                # 获取时间戳
                                tz_cn = timezone(timedelta(hours=8))
                                timestamp = datetime.now(tz_cn).strftime('%Y%m%d_%H%M%S')
                                
                                # 为文本框准备不含图片链接的内容
                                display_content = re.sub(r'!\[\[.*?\]\]\n?', '', markdown_content)
                                display_content = re.sub(r'!\[.*?\]\(.*?\)\n?', '', display_content)
                                display_content = re.sub(r'\n{3,}', '\n\n', display_content)
                                
                                # 文本框显示在上方
                                st.text_area(
                                    "📝 Markdown 内容（Ctrl/Cmd+A 全选，Ctrl/Cmd+C 复制）",
                                    value=display_content,
                                    height=380,  # 增加高度
                                    key="markdown_output"
                                )
                                
                                # 下载按钮和统计信息在下方
                                col1, col2 = st.columns([1, 1])
                                
                                with col1:
                                    if has_images:
                                        # 有图片时必须下载 ZIP（包含图片文件）
                                        st.download_button(
                                            label="📦 下载 MD + 图片",
                                            data=zip_data,
                                            file_name=f"flomo_export_{timestamp}.zip",
                                            mime="application/zip",
                                            use_container_width=True,
                                            help="包含 Markdown 文件和所有图片"
                                        )
                                    else:
                                        # 无图片时直接下载 MD 文件
                                        st.download_button(
                                            label="📥 下载 Markdown 文件",
                                            data=markdown_content,
                                            file_name=f"flomo_export_{timestamp}.md",
                                            mime="text/markdown",
                                            use_container_width=True
                                        )
                                
                                with col2:
                                    # 简洁的统计信息，垂直居中对齐
                                    char_count = f"{len(display_content):,}"
                                    line_count = f"{len(display_content.splitlines())}"
                                    stats_text = f"📊 {char_count} 字符 · {line_count} 行"
                                    if has_images:
                                        stats_text += " · 含图片"
                                    # 使用 HTML 实现垂直居中
                                    st.markdown(f"""
                                    <div style="height: 38px; display: flex; align-items: center; color: #808495; font-size: 14px;">
                                        {stats_text}
                                    </div>
                                    """, unsafe_allow_html=True)
                                
                        else:
                            # Obsidian 格式处理
                            tz_cn = timezone(timedelta(hours=8))
                            timestamp = datetime.now(tz_cn).strftime('%Y%m%d_%H%M%S')
                            
                            # 使用说明在上方
                            st.markdown("""
                            ### 📁 Obsidian 导出说明
                            
                            每条笔记将作为独立的 Markdown 文件保存，保持原有的：
                            - 📅 时间戳和元数据
                            - 🏷️ 标签关系
                            - 🔗 双向链接
                            - 📎 附件引用
                            
                            **使用方法：**
                            1. 点击下方按钮下载 ZIP 文件
                            2. 解压到你的 Obsidian 库目录
                            3. 在 Obsidian 中刷新文件列表即可看到所有笔记
                            """)
                            
                            # 下载按钮和导出信息在下方
                            col1, col2 = st.columns([1, 1])
                            
                            with col1:
                                st.download_button(
                                    label="📥 下载 Obsidian 笔记包",
                                    data=zip_data,
                                    file_name=f"obsidian_notes_{timestamp}.zip",
                                    mime="application/zip",
                                    use_container_width=True
                                )
                            
                            with col2:
                                # 简洁的统计信息，垂直居中对齐
                                info_parts = [f"📊 {note_count} 条笔记"]
                                if include_tags:
                                    info_parts.append("含标签")
                                if extra_tags:
                                    info_parts.append(f"+{', '.join(extra_tags)}")
                                if include_images:
                                    info_parts.append("含图片")
                                if include_audio:
                                    info_parts.append("含音频")
                                
                                # 使用 HTML 实现垂直居中
                                st.markdown(f"""
                                <div style="height: 38px; display: flex; align-items: center; color: #808495; font-size: 14px;">
                                    {" · ".join(info_parts)}
                                </div>
                                """, unsafe_allow_html=True)
                    
            except Exception as e:
                with status_container:
                    st.error(f"转换失败: {str(e)}")
else:
    # 右侧显示提示信息
    with result_container:
        st.info("""
        ### 👈 使用步骤
        
        1. **选择格式**：Markdown（单文件）或 Obsidian（多文件）
        2. **上传文件**：拖入 Flomo 导出的 ZIP 文件
        3. **获取结果**：自动转换完成后下载或复制
        
        **Markdown 格式**：适合快速复制到其他应用  
        **Obsidian 格式**：适合导入 Obsidian 笔记软件
        """)