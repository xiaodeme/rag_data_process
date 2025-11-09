#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
合并同名章节（续）脚本
- 找到所有同名章节对（原章节和续章节）
- 检查章节内容格式（markdown vs HTML）
- 只有当两个章节都是markdown格式（不包含HTML标签）时，才进行合并
- 当同名章节下内容都是html时，不进行合并处理
- 合并后删除"（续）"章节
"""

import re
from typing import List, Tuple, Optional


def normalize_title(title: str) -> str:
    """
    标准化标题文本，用于匹配同名章节
    移除"（续）"标记、首尾空白、统一空格、处理罗马字符等
    
    注意：文档中的罗马字符已统一为全角格式（Ⅰ、Ⅱ、Ⅲ等），
    此函数会将全角罗马字符转换为半角来统一匹配。
    """
    # 移除"（续）"标记
    title = title.replace("（续）", "").strip()
    
    # 移除章节编号前缀（如 "5.3 "、"5.3.1 " 等）
    # 匹配模式：开头的数字.数字... 后跟空格（可能前面有#和空格）
    title = re.sub(r'^#?\s*\d+(?:\.\d+)*\s+', '', title)
    
    # 统一全角半角括号：全角括号转半角
    title = title.replace('（', '(').replace('）', ')')
    
    # 统一全角半角空格
    title = title.replace("　", " ")  # 全角空格转半角
    
    # 统一罗马字符：将全角罗马数字转换为半角（用于匹配）
    # 注意：文档中已统一为全角格式（Ⅰ、Ⅱ、Ⅲ等），这里转换为半角以便匹配
    title = title.replace('Ⅲ', 'III').replace('Ⅱ', 'II').replace('Ⅰ', 'I')
    title = title.replace('Ⅳ', 'IV').replace('Ⅴ', 'V').replace('Ⅵ', 'VI')
    title = title.replace('Ⅶ', 'VII').replace('Ⅷ', 'VIII').replace('Ⅸ', 'IX')
    title = title.replace('Ⅹ', 'X')
    
    # 统一括号内的空格（T3N2M0 vs T3 N2 M0）
    # 移除括号内的所有空格
    title = re.sub(r'\(([^)]*)\)', lambda m: '(' + m.group(1).replace(' ', '') + ')', title)
    
    # 统一所有空格：多个空格合并为一个，然后移除所有空格
    # 先合并多个空格为一个
    title = re.sub(r'\s+', ' ', title)
    # 移除所有空格（简化处理，用于匹配）
    title = title.replace(' ', '')
    
    # 移除首尾空白和#标记
    title = title.strip()
    if title.startswith('#'):
        title = title[1:].strip()
    
    return title


def is_markdown_format(content: str) -> bool:
    """
    判断章节内容是否为markdown格式
    判断标准：不包含HTML标签（如<table>、<tr>、<td>等）
    
    需求：对同名章节，且仅当章节下的内容确定是markdown格式时，对内容进行合并为一处
    当同名章节下内容都是html时，不进行合并处理
    
    :param content: 章节内容
    :return: 如果是markdown格式返回True，如果是HTML格式返回False
    """
    if not content or not content.strip():
        return True  # 空内容视为markdown格式
    
    content_lower = content.lower()
    
    # 检查是否包含HTML标签
    # 常见的HTML标签：<table>, <tr>, <td>, <th>, <div>, <span>, <p>, <br>, <img>, <a>等
    html_tags = ['<table', '<tr', '<td', '<th', '<div', '<span', '<p>', '<br', '<img', '<a ', '<ul', '<ol', '<li']
    
    for tag in html_tags:
        if tag in content_lower:
            return False  # 包含HTML标签，不是markdown格式
    
    # 不包含HTML标签，认为是markdown格式
    return True


def is_html_table(content: str) -> bool:
    """
    判断内容是否为HTML格式表格
    HTML表格特征：包含 <table> 标签
    """
    return '<table>' in content or '<TABLE>' in content


def has_complex_table(content: str) -> bool:
    """
    检查内容中是否包含复杂表格（有rowspan或colspan属性）
    
    复杂表格定义：
    - 包含rowspan属性（跨行合并单元格）
    - 包含colspan属性（跨列合并单元格）
    
    需求规则：如果同名章节下任意表格存在复杂表格，都不进行markdown转换和合并
    
    :param content: 章节内容
    :return: 如果包含复杂表格返回True，否则返回False
    """
    if not content:
        return False
    
    # 检查是否包含rowspan或colspan属性
    # 使用正则表达式匹配：rowspan= 或 colspan= （不区分大小写）
    # 支持格式：rowspan=4, rowspan="4", colspan=3, colspan="3" 等
    has_rowspan = bool(re.search(r'rowspan\s*=', content, re.IGNORECASE))
    has_colspan = bool(re.search(r'colspan\s*=', content, re.IGNORECASE))
    
    return has_rowspan or has_colspan


def get_section_content(content: str, title_end: int, next_title_start: Optional[int] = None) -> str:
    """
    获取章节标题后的内容（直到下一个章节标题或文件末尾）
    """
    # 从标题结束位置开始
    content_start = title_end
    
    # 跳过标题后的空行
    while content_start < len(content) and content[content_start] in '\n\r':
        content_start += 1
    
    # 如果指定了下一个标题位置，内容到下一个标题前
    if next_title_start is not None:
        content_end = next_title_start
    else:
        content_end = len(content)
    
    # 获取内容，移除末尾空行
    section_content = content[content_start:content_end].rstrip()
    return section_content


def find_all_sections(content: str) -> List[Tuple[int, int, str, bool]]:
    """
    找到所有章节标题
    返回: [(start_pos, end_pos, title_text, is_continued), ...]
    """
    sections = []
    pattern = r'^#+\s+([^\n]+)$'
    
    for match in re.finditer(pattern, content, re.MULTILINE):
        title_text = match.group(1).strip()
        is_continued = '（续）' in title_text
        sections.append((match.start(), match.end(), title_text, is_continued))
    
    return sections


def merge_markdown_content(orig_content: str, cont_content: str) -> str:
    """
    合并两个markdown格式的章节内容
    如果都是markdown表格，则合并表格数据行
    否则简单拼接内容
    """
    orig_lines = orig_content.split('\n')
    cont_lines = cont_content.split('\n')
    
    # 找到原章节表格的开始和结束位置
    orig_table_start = -1
    orig_table_end = len(orig_lines)
    for i, line in enumerate(orig_lines):
        stripped = line.strip()
        if stripped.startswith('|') and orig_table_start == -1:
            orig_table_start = i
        elif orig_table_start >= 0:
            # 如果已经找到表格开始，检查是否是表格行
            if not stripped:
                # 空行，继续查找
                continue
            elif not stripped.startswith('|'):
                # 非表格行，表格结束
                orig_table_end = i
                break
    
    # 找到续章节表格的开始位置
    cont_table_start = -1
    for i, line in enumerate(cont_lines):
        if line.strip().startswith('|'):
            cont_table_start = i
            break
    
    if orig_table_start >= 0 and cont_table_start >= 0:
        # 提取原章节表格前的其他内容（如果有）
        orig_before_table = '\n'.join(orig_lines[:orig_table_start]).rstrip()
        
        # 提取原章节表格：从表头开始到表格结束的所有行
        orig_table_lines = orig_lines[orig_table_start:orig_table_end]
        
        # 提取原章节表格后的其他内容（如果有）
        orig_after_table = '\n'.join(orig_lines[orig_table_end:]).rstrip()
        
        # 提取续章节表格：跳过表头和分隔行，只取数据行
        # 找到分隔行（通常是第二行，包含---）
        cont_data_start = cont_table_start + 1
        if cont_data_start < len(cont_lines):
            # 检查下一行是否是分隔行
            if '---' in cont_lines[cont_data_start] or '|' in cont_lines[cont_data_start]:
                # 如果包含---，跳过这一行
                if '---' in cont_lines[cont_data_start]:
                    cont_data_start += 1
        
        # 提取续章节的数据行（从cont_data_start开始的所有以|开头的行）
        cont_data_lines = []
        for i in range(cont_data_start, len(cont_lines)):
            line = cont_lines[i]
            stripped = line.strip()
            if stripped.startswith('|'):
                cont_data_lines.append(line)
            elif stripped and cont_data_lines:
                # 遇到非表格行，停止提取
                break
        
        # 合并：原章节表格前的内容 + 原章节表格 + 续章节的数据行 + 原章节表格后的内容
        merged_parts = []
        if orig_before_table:
            merged_parts.append(orig_before_table)
        
        # 合并表格：原章节表格 + 续章节的数据行
        merged_table_lines = orig_table_lines + cont_data_lines
        merged_parts.append('\n'.join(merged_table_lines))
        
        if orig_after_table:
            merged_parts.append(orig_after_table)
        
        return '\n\n'.join(part for part in merged_parts if part.strip())
    else:
        # 如果找不到表格，简单拼接
        if orig_content.strip():
            return orig_content.rstrip() + '\n\n' + cont_content.strip()
        else:
            return cont_content.strip()


def convert_markdown_table_to_html(markdown_table: str) -> str:
    """
    将Markdown表格转换为HTML表格格式
    
    :param markdown_table: Markdown格式的表格字符串（可能包含多行）
    :return: HTML格式的表格字符串
    """
    lines = [line for line in markdown_table.strip().split('\n') if line.strip()]
    if not lines:
        return markdown_table
    
    # 跳过分隔行（包含---的行）
    data_lines = [line for line in lines if '---' not in line.strip()]
    if not data_lines:
        return markdown_table
    
    # 解析表头（第一行）
    header_line = data_lines[0].strip()
    # 分割单元格，去除首尾空元素
    header_cells = [cell.strip() for cell in header_line.split('|')[1:-1]]
    
    # 构建HTML表格
    html_rows = ['<table>']
    html_rows.append('<tr>' + ''.join(f'<td>{cell}</td>' for cell in header_cells) + '</tr>')
    
    # 解析数据行
    for line in data_lines[1:]:
        line = line.strip()
        if line.startswith('|'):
            cells = [cell.strip() for cell in line.split('|')[1:-1]]
            html_rows.append('<tr>' + ''.join(f'<td>{cell}</td>' for cell in cells) + '</tr>')
    
    html_rows.append('</table>')
    return ''.join(html_rows)


def revert_markdown_tables_in_continued_sections(content: str) -> Tuple[str, int]:
    """
    需求：如果原章节包含复杂表格，续章节不应被转换为Markdown
    
    此函数检查所有同名章节对，如果原章节包含复杂表格，
    且续章节是Markdown格式（包含Markdown表格），则将续章节的Markdown表格转换回HTML格式
    
    :param content: 文档内容
    :return: (处理后的内容, 转换的表格数量)
    """
    sections = find_all_sections(content)
    if not sections:
        return content, 0
    
    # 构建标题到位置的映射
    title_map = {}
    for idx, (start, end, title_text, is_continued) in enumerate(sections):
        normalized = normalize_title(title_text)
        if normalized not in title_map:
            title_map[normalized] = []
        title_map[normalized].append((start, end, title_text, is_continued, idx))
    
    # 找到所有需要处理的续章节对
    section_pairs = []
    for idx, (start, end, title_text, is_continued) in enumerate(sections):
        if is_continued:
            normalized = normalize_title(title_text)
            if normalized in title_map:
                best_orig_idx = -1
                for orig_start, orig_end, orig_title, orig_is_continued, orig_idx in title_map[normalized]:
                    if not orig_is_continued and orig_idx < idx:
                        if best_orig_idx == -1 or orig_idx > best_orig_idx:
                            best_orig_idx = orig_idx
                
                if best_orig_idx >= 0:
                    section_pairs.append((best_orig_idx, idx, normalized))
    
    # 从后往前处理，避免位置偏移
    section_pairs.sort(reverse=True, key=lambda x: x[1])
    
    revert_count = 0
    result_content = content
    
    for orig_idx, cont_idx, normalized_title in section_pairs:
        # 获取原章节和续章节的位置
        orig_start, orig_end, orig_title, _ = sections[orig_idx]
        cont_start, cont_end, cont_title, _ = sections[cont_idx]
        
        # 找到下一个章节的位置
        next_section_start = None
        if cont_idx + 1 < len(sections):
            next_section_start = sections[cont_idx + 1][0]
        else:
            next_section_start = len(result_content)
        
        # 获取原章节和续章节的内容
        orig_content = get_section_content(result_content, orig_end, cont_start)
        cont_content = get_section_content(result_content, cont_end, next_section_start)
        
        # 检查原章节是否包含复杂表格
        orig_has_complex = has_complex_table(orig_content)
        
        # 检查续章节是否是Markdown格式且包含Markdown表格
        cont_is_markdown = is_markdown_format(cont_content)
        has_markdown_table = '|' in cont_content and '---' in cont_content
        
        # 如果原章节包含复杂表格，且续章节是Markdown格式（包含Markdown表格），则转换回HTML
        if orig_has_complex and cont_is_markdown and has_markdown_table:
            # 找到续章节中Markdown表格的位置并转换为HTML
            lines = cont_content.split('\n')
            new_lines = []
            i = 0
            while i < len(lines):
                line = lines[i]
                stripped = line.strip()
                # 检测Markdown表格开始（以|开头的行）
                if stripped.startswith('|') and '---' not in stripped:
                    # 收集整个表格
                    table_lines = [lines[i]]
                    i += 1
                    # 跳过分隔行
                    if i < len(lines) and '---' in lines[i]:
                        table_lines.append(lines[i])
                        i += 1
                    # 收集数据行
                    while i < len(lines):
                        stripped_next = lines[i].strip()
                        if stripped_next.startswith('|'):
                            table_lines.append(lines[i])
                            i += 1
                        elif not stripped_next:
                            # 空行，可能是表格结束，保留空行
                            i += 1
                            break
                        else:
                            # 非表格行，表格结束
                            break
                    
                    # 转换Markdown表格为HTML
                    markdown_table = '\n'.join(table_lines)
                    html_table = convert_markdown_table_to_html(markdown_table)
                    new_lines.append(html_table)
                else:
                    new_lines.append(lines[i])
                    i += 1
            
            # 替换续章节内容
            new_cont_content = '\n'.join(new_lines)
            
            # 找到续章节标题后内容的开始位置
            cont_content_start = cont_end
            while cont_content_start < len(result_content) and result_content[cont_content_start] in '\n\r':
                cont_content_start += 1
            
            # 计算替换前后的字符数变化
            old_length = next_section_start - cont_content_start
            new_length = len('\n\n' + new_cont_content + '\n')
            deleted_chars = old_length - new_length
            
            # 替换续章节内容
            result_content = (
                result_content[:cont_content_start] +
                '\n\n' + new_cont_content + '\n' +
                result_content[next_section_start:]
            )
            
            # 更新sections列表中的位置（因为内容已经改变）
            for i in range(cont_idx + 1, len(sections)):
                old_start, old_end, old_title, old_is_continued = sections[i]
                sections[i] = (old_start - deleted_chars, old_end - deleted_chars, old_title, old_is_continued)
            
            revert_count += 1
            print(f"  [REVERT] 将续章节Markdown表格转换回HTML: {normalized_title}")
    
    return result_content, revert_count


def merge_markdown_sections(content: str) -> Tuple[str, int]:
    """
    合并同名章节（仅当都是markdown格式时）
    返回: (合并后的内容, 合并的章节数)
    """
    sections = find_all_sections(content)
    if not sections:
        return content, 0
    
    # 构建标题到位置的映射
    # key: 标准化后的标题, value: [(start, end, title_text, is_continued, index), ...]
    title_map = {}
    for idx, (start, end, title_text, is_continued) in enumerate(sections):
        normalized = normalize_title(title_text)
        if normalized not in title_map:
            title_map[normalized] = []
        title_map[normalized].append((start, end, title_text, is_continued, idx))
    
    # 找到所有需要处理的续章节对
    section_pairs = []
    for idx, (start, end, title_text, is_continued) in enumerate(sections):
        if is_continued:
            normalized = normalize_title(title_text)
            # 查找对应的原章节（找到最近的原章节）
            if normalized in title_map:
                best_orig_idx = -1
                for orig_start, orig_end, orig_title, orig_is_continued, orig_idx in title_map[normalized]:
                    if not orig_is_continued and orig_idx < idx:
                        if best_orig_idx == -1 or orig_idx > best_orig_idx:
                            best_orig_idx = orig_idx
                
                if best_orig_idx >= 0:
                    section_pairs.append((best_orig_idx, idx, normalized))
    
    # 从后往前处理，避免位置偏移
    section_pairs.sort(reverse=True, key=lambda x: x[1])
    
    merge_count = 0
    result_content = content
    
    for orig_idx, cont_idx, normalized_title in section_pairs:
        # 获取原章节和续章节的位置
        orig_start, orig_end, orig_title, _ = sections[orig_idx]
        cont_start, cont_end, cont_title, _ = sections[cont_idx]
        
        # 找到下一个章节的位置（用于确定内容范围）
        next_section_start = None
        if cont_idx + 1 < len(sections):
            next_section_start = sections[cont_idx + 1][0]
        
        # 获取原章节内容
        orig_content = get_section_content(result_content, orig_end, cont_start)
        
        # 获取续章节内容
        cont_content = get_section_content(result_content, cont_end, next_section_start)
        
        # 检查格式：判断章节内容是否为markdown格式
        # 需求：仅当章节下的内容确定是markdown格式时，对内容进行合并为一处
        # 当同名章节下内容都是html时，不进行合并处理
        orig_is_markdown = is_markdown_format(orig_content)
        cont_is_markdown = is_markdown_format(cont_content)
        
        # 检查是否包含复杂表格（rowspan/colspan）
        # 需求规则：如果同名章节下任意表格存在复杂表格，都不进行合并
        # 复杂表格定义：包含rowspan或colspan属性的HTML表格
        orig_has_complex = has_complex_table(orig_content)
        cont_has_complex = has_complex_table(cont_content)
        
        # 合并条件：只有当两个章节都是markdown格式（不包含HTML标签），
        # 且都不包含复杂表格时，才进行合并
        # 如果任一章节包含复杂表格，则跳过合并（符合需求规则）
        if (orig_is_markdown and cont_is_markdown and
            not orig_has_complex and not cont_has_complex):
            # 合并markdown内容
            merged_content = merge_markdown_content(orig_content, cont_content)
            
            # 使用原始位置信息（从后往前处理，所以位置仍然有效）
            # 找到下一个章节的位置（用于确定续章节的结束位置）
            next_section_start = None
            if cont_idx + 1 < len(sections):
                next_section_start = sections[cont_idx + 1][0]
            else:
                next_section_start = len(result_content)
            
            # 找到原章节标题后内容的开始位置
            orig_content_start = orig_end
            while orig_content_start < len(result_content) and result_content[orig_content_start] in '\n\r':
                orig_content_start += 1
            
            # 重新构建内容：
            # 1. 保留原章节标题 + 一个空行
            # 2. 替换原章节内容为合并后的内容
            # 3. 删除续章节（从续章节标题开始到下一个章节标题之前）
            
            # 计算删除前后的字符数变化
            old_length = next_section_start - orig_content_start
            new_length = len('\n\n' + merged_content + '\n')
            deleted_chars = old_length - new_length
            
            # 确保标题后只有一个空行
            result_content = (
                result_content[:orig_end] + 
                '\n\n' + merged_content + '\n' +
                result_content[next_section_start:]
            )
            
            # 更新sections列表中的位置（因为内容已经改变）
            # 后续章节的位置需要向前移动（减少deleted_chars个字符）
            for i in range(cont_idx + 1, len(sections)):
                old_start, old_end, old_title, old_is_continued = sections[i]
                sections[i] = (old_start - deleted_chars, old_end - deleted_chars, old_title, old_is_continued)
            
            merge_count += 1
            print(f"  [OK] 合并章节: {normalized_title}")
        else:
            # 不合并，记录原因
            reasons = []
            if orig_has_complex:
                reasons.append("原章节包含复杂表格")
            if cont_has_complex:
                reasons.append("续章节包含复杂表格")
            if not orig_is_markdown:
                reasons.append("原章节为HTML格式")
            if not cont_is_markdown:
                reasons.append("续章节为HTML格式")
            
            reason_str = "、".join(reasons) if reasons else "未知原因"
            print(f"  [SKIP] 跳过章节: {normalized_title} ({reason_str})")
            
            # 需求规则：如果同名章节下任意表格存在复杂表格，都不进行markdown转换
            # 如果原章节包含复杂表格，但续章节已经是Markdown格式，需要检查并警告
            # 注意：这里只记录警告，不进行转换，因为转换应该在表格转换阶段处理
            if orig_has_complex and cont_is_markdown:
                # 检查续章节是否包含Markdown表格
                if '|' in cont_content and '---' in cont_content:
                    print(f"  [WARN] 续章节已经是Markdown格式，但原章节包含复杂表格，按照需求规则，续章节不应该被转换为Markdown")
    
    return result_content, merge_count


def main():
    input_file = 'pro_data/2025_csco_nsclc_full_人工_clean.md'
    output_file = 'pro_data/2025_csco_nsclc_full_人工_clean.md'
    
    print(f"正在读取文件: {input_file}")
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print("开始合并同名章节（仅markdown格式）...\n")
    merged_content, merge_count = merge_markdown_sections(content)
    
    print(f"\n合并完成！共合并了 {merge_count} 个章节")
    
    print(f"正在保存到: {output_file}")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(merged_content)
    
    print("保存完成！")


if __name__ == '__main__':
    main()

