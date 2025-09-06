"""
测试转换器功能
"""
import os
import sys
import tempfile
import zipfile
from pathlib import Path
from flomo_converter import FlomoToObsidianConverter

def test_converter():
    # 创建测试 ZIP 文件
    test_zip_path = "test_flomo.zip"
    
    # 获取原始 flomo 导出文件夹路径
    source_dir = Path(__file__).parent.parent
    
    # 创建 ZIP 文件
    with zipfile.ZipFile(test_zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        # 添加 HTML 文件
        html_file = source_dir / "kuma的笔记.html"
        if html_file.exists():
            zipf.write(html_file, "kuma的笔记.html")
        
        # 添加文件夹
        file_dir = source_dir / "file"
        if file_dir.exists():
            for root, dirs, files in os.walk(file_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, source_dir)
                    zipf.write(file_path, arcname)
    
    print(f"✅ 创建测试 ZIP 文件: {test_zip_path}")
    
    # 测试转换
    converter = FlomoToObsidianConverter()
    
    try:
        output_dir = "test_output"
        
        def progress_callback(progress, message):
            print(f"[{progress*100:.0f}%] {message}")
        
        output_zip, note_count = converter.convert_from_zip(
            test_zip_path,
            output_dir,
            progress_callback=progress_callback
        )
        
        print(f"\n✅ 转换成功！")
        print(f"- 转换笔记数: {note_count}")
        print(f"- 输出文件: {output_zip}")
        
        # 检查输出
        with zipfile.ZipFile(output_zip, 'r') as zipf:
            files = zipf.namelist()
            print(f"\n输出文件列表 (前10个):")
            for file in files[:10]:
                print(f"  - {file}")
            if len(files) > 10:
                print(f"  ... 还有 {len(files) - 10} 个文件")
        
        # 清理
        os.unlink(test_zip_path)
        os.unlink(output_zip)
        
    except Exception as e:
        print(f"\n❌ 转换失败: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # 清理
        if os.path.exists(test_zip_path):
            os.unlink(test_zip_path)

if __name__ == "__main__":
    test_converter()
