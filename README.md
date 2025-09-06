# Flomo to Obsidian 转换器

将 Flomo 导出的笔记转换为 Obsidian 可导入的格式。

## 功能特点

- ✅ 保留原始笔记的时间戳
- ✅ 转换 HTML 格式为 Markdown
- ✅ 保留所有图片和音频附件
- ✅ 保留标签（#tag 格式）
- ✅ 保留双链关系（[[link]] 格式）
- ✅ 自动生成笔记元数据
- ✅ 友好的 Web 界面，支持拖拽上传
- ✅ 实时转换进度显示
- ✅ 可配置的转换选项：
  - 选择是否导入原有标签
  - 为所有笔记添加额外标签
  - 选择是否包含图片附件
  - 选择是否包含音频附件
- ✅ 高级功能：
  - 预览并选择要导出的笔记
  - 支持导出为单个 Markdown 文件
  - 单文件模式支持一键复制内容
  - 分页浏览大量笔记
  - 全选/取消全选功能

## 本地运行

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 运行应用：
```bash
streamlit run app.py
```

3. 在浏览器中打开显示的 URL（通常是 http://localhost:8501）

## 部署到 Streamlit Cloud

1. Fork 或上传此项目到 GitHub
2. 访问 [share.streamlit.io](https://share.streamlit.io)
3. 使用 GitHub 账号登录
4. 点击 "New app"
5. 选择你的仓库和 `app.py` 文件
6. 点击 "Deploy"

## 使用方法

1. 从 Flomo 导出你的笔记（ZIP 格式）
2. 打开转换器网页
3. 将 ZIP 文件拖拽到上传区域
4. 点击"开始转换"
5. 等待转换完成，自动下载结果
6. 将下载的 ZIP 解压到 Obsidian 库中

## 技术细节

### 转换规则

- **时间戳**: 保留在笔记的 YAML front matter 中
- **标签**: 原样保留 `#tag` 格式，支持多级标签如 `#area/health/sleep`
- **双链**: 保留 `[[link]]` 格式
- **图片**: 转换为 `![[attachments/image.jpg]]` 格式
- **音频**: 转换为 `[[attachments/audio.m4a]]` 格式
- **HTML 标签**: 转换为对应的 Markdown 格式

### 文件结构

转换后的文件结构：
```
obsidian_notes/
├── attachments/        # 所有媒体文件
│   ├── image1.jpg
│   ├── audio1.m4a
│   └── ...
├── 20250821_095313_如何早睡.md
├── 20250820_080404_一个可能的副业方向.md
└── ...
```

## 注意事项

- 最大支持 100MB 的 ZIP 文件
- 确保 Flomo 导出文件是标准格式
- 转换后请检查笔记格式是否符合预期

## License

MIT
