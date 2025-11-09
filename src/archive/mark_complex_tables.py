#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
标记复杂表格脚本

功能：
1. 检测文件中所有包含rowspan/colspan的复杂表格
2. 在复杂表格前后添加注释，说明这是复杂表格，后续会单独处理
3. 确保这些表格保持HTML格式，不会被转换为markdown

注意：
- 此脚本只添加注释，不修改表格内容
- 不影响其他简单表格的处理
"""

import re
import sys
from pathlib import Path


def find_complex_tables(content: str) -> list:
    """
    查找所有包含rowspan或colspan的复杂表格
    
    :param content: 文件内容
    :return: 复杂表格列表，每个元素为(开始位置, 结束位置, 表格内容)
    """
    complex_tables = []
    
    # 匹配HTML表格（支持跨行）
    table_pattern = r'<table[^>]*>.*?</table>'
    
    for match in re.finditer(table_pattern, content, re.DOTALL | re.IGNORECASE):
        table_content = match.group(0)
        
        # 检查是否包含rowspan或colspan
        if re.search(r'rowspan\s*=', table_content, re.IGNORECASE) or \
           re.search(r'colspan\s*=', table_content, re.IGNORECASE):
            complex_tables.append((
                match.start(),
                match.end(),
                table_content
            ))
    
    return complex_tables


def add_comments_to_complex_tables(content: str) -> tuple[str, dict]:
    """
    在复杂表格前后添加注释
    
    :param content: 文件内容
    :return: (处理后的内容, 统计信息)
    """
    complex_tables = find_complex_tables(content)
    
    if not complex_tables:
        return content, {
            '检测到的复杂表格数量': 0,
            '已添加注释的表格数量': 0
        }
    
    # 从后往前处理，避免位置偏移问题
    complex_tables.sort(key=lambda x: x[0], reverse=True)
    
    result_content = content
    added_count = 0
    
    comment_before = '\n<!-- 复杂表格（包含rowspan/colspan）：后续会单独处理，请保持HTML格式 -->\n'
    comment_after = '\n<!-- 复杂表格结束 -->\n'
    
    # 同时添加Markdown注释（更明显）
    markdown_comment_before = '\n<!--\n复杂表格（包含rowspan/colspan）：后续会单独处理，请保持HTML格式\n-->\n'
    markdown_comment_after = '\n<!--\n复杂表格结束\n-->\n'
    
    for start, end, table_content in complex_tables:
        # 检查是否已经有注释
        before_text = result_content[max(0, start - 300):start]
        after_text = result_content[end:min(len(result_content), end + 300)]
        
        # 如果前后已经有注释，跳过
        if '复杂表格（包含rowspan/colspan）' in before_text or \
           '复杂表格结束' in after_text:
            continue
        
        # 在表格前添加注释（使用多行注释格式，更明显）
        result_content = result_content[:start] + markdown_comment_before + result_content[start:]
        
        # 更新end位置（因为前面插入了注释）
        new_end = end + len(markdown_comment_before)
        
        # 在表格后添加注释
        result_content = result_content[:new_end] + markdown_comment_after + result_content[new_end:]
        
        added_count += 1
    
    stats = {
        '检测到的复杂表格数量': len(complex_tables),
        '已添加注释的表格数量': added_count
    }
    
    return result_content, stats


def process_file(file_path: str) -> dict:
    """
    处理单个文件
    
    :param file_path: 文件路径
    :return: 处理统计信息
    """
    file_path = Path(file_path)
    
    if not file_path.exists():
        print(f"错误：文件不存在 {file_path}")
        return {}
    
    # 读取文件
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception as e:
        print(f"错误：读取文件失败 {file_path}: {e}")
        return {}
    
    # 处理复杂表格
    new_content, stats = add_comments_to_complex_tables(content)
    
    # 如果有变化，写回文件
    if new_content != content:
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f"✓ 已处理文件: {file_path}")
            print(f"  - 检测到复杂表格: {stats['检测到的复杂表格数量']} 个")
            print(f"  - 已添加注释: {stats['已添加注释的表格数量']} 个")
        except Exception as e:
            print(f"错误：写入文件失败 {file_path}: {e}")
            return {}
    else:
        print(f"ℹ 文件无需处理: {file_path}")
        print(f"  - 检测到复杂表格: {stats['检测到的复杂表格数量']} 个")
    
    return stats


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python mark_complex_tables.py <文件路径>")
        print("示例: python mark_complex_tables.py pro_data/2025_csco_nsclc_full_人工_clean.md")
        sys.exit(1)
    
    file_path = sys.argv[1]
    stats = process_file(file_path)
    
    if stats:
        print("\n处理完成！")
        print(f"统计信息: {stats}")


if __name__ == '__main__':
    main()

