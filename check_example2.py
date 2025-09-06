from flomo_converter import FlomoToObsidianConverter

# 创建一个示例笔记
html_content = """
<div class="memo">
    <div class="time">2025-08-21 09:53:13</div>
    <div class="content"><p>如何早睡</p><ol><li><p>清除睡眠阻碍</p><ul><li><p>事务性阻碍：优先完成睡前必须做的事情，如运动、洗澡</p></li><li><p>心理阻碍（不想睡觉，不想当天结束）：入睡时播客、阅读（有声书）</p></li></ul></li><li><p>晚上不安排压力大、复杂的工作，可留到第二天早上</p></li></ol><p>#type/方法 #area/健康/身体/睡眠 </p></div>
    <div class="files"></div>
</div>
"""

converter = FlomoToObsidianConverter()
notes = converter.parse_flomo_html(f'<html><body>{html_content}</body></html>')

if notes:
    print("转换后的 Obsidian 格式:")
    print(notes[0].to_obsidian_content())
    print("\n" + "="*50 + "\n")
    
    # 带图片的示例
    html_with_image = """
    <div class="memo">
        <div class="time">2025-08-16 22:20:26</div>
        <div class="content"><p>勇敢不是莽撞，不是一时的头脑发热、趁兴而为。</p><p>#type/想法 </p></div>
        <div class="files"><img src="file/2025-08-16/79410/1755354118.6285381_zltRuhWD.jpg" /><img src="file/2025-08-16/79410/audio_record_watch_1755353957_6kLiFoAn.m4a" /></div>
    </div>
    """
    
    notes2 = converter.parse_flomo_html(f'<html><body>{html_with_image}</body></html>')
    if notes2:
        print("带附件的笔记转换:")
        print(notes2[0].to_obsidian_content())
        print("\n文件列表:", notes2[0].files)
