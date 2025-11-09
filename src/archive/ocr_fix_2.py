#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OCR识别错误修复脚本
用于分析和修复OCR识别产生的字符和格式错误
"""

import os
import re
from typing import Dict, List, Tuple


def create_output_directory(output_dir: str) -> None:
    """
    创建输出目录
    :param output_dir: 输出目录路径
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"创建输出目录: {output_dir}")


def read_document(file_path: str) -> str:
    """
    读取文档内容
    :param file_path: 文件路径
    :return: 文档内容
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        print(f"成功读取文档: {file_path}")
        return content
    except Exception as e:
        print(f"读取文档失败: {e}")
        raise


def save_document(file_path: str, content: str) -> None:
    """
    保存文档内容
    :param file_path: 文件路径
    :param content: 文档内容
    """
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"保存文档: {file_path}")
    except Exception as e:
        print(f"保存文档失败: {e}")
        raise


def identify_ocr_errors(content: str) -> List[Tuple[str, str, int]]:
    """
    识别OCR错误并返回错误列表
    :param content: 文档内容
    :return: 错误列表 [(错误模式, 修复建议, 出现次数)]
    """
    errors = []
    
    # 常见的OCR错误模式（优化：支持小数）
    ocr_patterns = [
        # 数学符号错误
        (r'\$(\s*)\\mathrm\{(.*?)\}(\s*)\\mathrm\{(.*?)\}(\s*)\\mathrm\{(.*?)\}\$', r'$\1\2\3\4\5\6$', "数学符号中的多余空格"),
        # 表格中的错误
        (r'(\d+)\s*~\s*(\d+)', r'\1~\2', "数字范围中的多余空格"),
        # 章节编号错误
        (r'#\s+(\d)', r'# \1', "章节标题中的格式错误"),
        # 特殊字符错误
        (r'(\w)\s*\*\s*(\w)', r'\1*\2', "星号周围的多余空格"),
        # 连续空格
        (r' {2,}', ' ', "连续空格"),
        # 行尾空格
        (r' +$', '', "行尾空格"),
        # 行首空格
        (r'^ +', '', "行首空格"),
    ]
    
    for pattern, replacement, description in ocr_patterns:
        matches = re.findall(pattern, content)
        if matches:
            errors.append((pattern, replacement, len(matches)))
    
    return errors


def fix_formula_errors(content: str) -> Tuple[str, Dict[str, int]]:
    """
    修复数学公式中的OCR错误
    :param content: 原始内容
    :return: (修复后的内容, 修复统计)
    """
    fixed_content = content
    fix_stats = {}
    
    # 优化公式修复规则（按优先级排序，确保高优先级规则先执行）
    formula_rules = [
        # 1. 修复OCR错误：parallel符号被误识别为III（最高优先级）
        (r'\$\\parallel\s*\\parallel\s*\\mathbf\{([AB])\}([^$]*?)\$', r'$\\mathrm{III}\\mathrm{\1}\2$', "修复parallel符号OCR错误"),
        # 2. 统一公式格式：\mathbf -> \mathrm
        (r'\$([^$]*?)\\mathbf\{([TNM])\}_(\d+)([^$]*?)\$', r'$\1\\mathrm{\2}_\3\4$', "统一公式中的\\mathbf格式"),
        (r'\\mathbf\{([TNM])\}_(\d+)', r'\\mathrm{\1}_\2', "统一公式格式：\\mathbf -> \\mathrm"),
        # 3. 罗马数字+字母公式转换
        (r'\$\\mathrm\{([IVX]+)\}\\mathrm\{([A-Z])\}([^$]*?)\$', r'\1\2\3', "将罗马数字+字母公式转换为纯文本格式"),
        # 4. 字母+下标公式转换
        (r'\$\\mathrm\{([A-Z])\}_(\d+)\$', r'\1\2', "将字母+下标公式转换为纯文本格式"),
        # 5. TNM分期公式转换
        (r'\$\\mathrm\{T\}_(\d+)\\mathrm\{N\}_(\d+)\\mathrm\{M\}_(\d+)\$', r'T\1N\2M\3', "将TNM分期公式转换为纯文本格式"),
        (r'\(\\mathrm\{T\}_(\d+)\\mathrm\{N\}_(\d+)\\mathrm\{M\}_(\d+)\)', r'(T\1N\2M\3)', "将括号内TNM分期公式转换为纯文本格式"),
        # 6. 等式/范围公式转换
        (r'\$\\mathrm\{([A-Z]+)\}\s*=\s*(\d+)\\sim\s*(\d+)\$', r'\1 = \2~\3', "将\\mathrm等式范围公式转换为纯文本格式"),
        (r'\$\\mathrm\{([A-Z]+)\}\\sim\s*(\d+)\$', r'\1~\2', "将\\mathrm范围公式转换为纯文本格式"),
        # 7. 数字×数字公式转换
        (r'\$(\d+)\s*\\times\s*(\d+)\$', r'\1×\2', "将数字×数字公式转换为纯文本格式"),
        # 8. 百分比公式转换
        (r'\$(\d+(?:\.\d+)?)\\%\$', r'\1%', "将百分比公式转换为纯文本格式"),
        # 9. 纯字母公式转换
        (r'\$([A-Z]{2,})\$', r'\1', "将纯字母公式转换为纯文本格式"),
        # 10. 简单等式公式转换
        (r'\$([A-Z])\s*=\s*([0-9.]+)\$', r'\1 = \2', "将等式公式转换为纯文本格式"),
        (r'\$([A-Z])\s*<\s*([0-9.]+)\$', r'\1 < \2', "将小于不等式公式转换为纯文本格式"),
        (r'\$([A-Z])\s*>\s*([0-9.]+)\$', r'\1 > \2', "将大于不等式公式转换为纯文本格式"),
        # 11. 范围公式转换（支持小数）
        (r'\$(\d+(?:\.\d+)?)\s*\\sim\s*(\d+(?:\.\d+)?)\$', r'\1~\2', "将范围公式转换为纯文本格式"),
        # 12. 运算符公式转换
        (r'\$([+\-*/])\$', r'\1', "将运算符公式转换为纯文本格式"),
        (r'\$\\geqslant\s*(\d+(?:\.\d+)?)\$', r'≥\1', "将大于等于公式转换为纯文本格式"),
        (r'\$\\leqslant\s*(\d+(?:\.\d+)?)\$', r'≤\1', "将小于等于公式转换为纯文本格式"),
        # 13. 复杂百分比公式转换
        (r'\$\\geqslant\s*(\d+(?:\.\d+)?)\\%\$', r'≥\1%', "将大于等于百分比公式转换为纯文本格式"),
        # 14. 复杂等式公式转换
        (r'\$([A-Z]{2,})\s*=\s*([0-9.]+)\$', r'\1 = \2', "将复杂等式公式转换为纯文本格式"),
        # 15. 复杂范围百分比公式转换
        (r'\$(\d+(?:\.\d+)?)\\%\s+CI\s+(\d+(?:\.\d+)?)\\%\s*\\sim\s*(\d+(?:\.\d+)?)\\%\$', r'\1% CI \2%~\3%', "将复杂范围百分比公式转换为纯文本格式"),
        # 16. 上标公式转换
        (r'\$\^([+\-])\$', r'\1', "将上标运算符公式转换为纯文本格式"),
        # 17. 罗马数字范围公式转换
        (r'\$\\mathrm\{([IVX]+)\}\\sim\s*\\mathrm\{([IVX]+)\}\$', r'\1~\2', "将\\mathrm罗马数字范围公式转换为纯文本格式"),
        # 18. 范围下标公式转换
        (r'\$\\mathrm\{([A-Z])\}_\{(\d+)\s*-\s*(\d+)\}\$', r'\1\2-\3', "将\\mathrm范围下标公式转换为纯文本格式"),
        # 19. 普通公式转换（兜底规则）
        (r'\$([^$]+)\$', r'\1', "将剩余公式转换为纯文本格式（去除$符号）"),
        # 20. 处理嵌套公式
        (r'\\mathrm\{([A-Z])\}_\{(\d+)\\mathrm\{([a-z]+)\}\}\\mathrm\{([A-Z])\}_(\d+)', r'\1\2\3\4\5', "将嵌套\\mathrm下标公式转换为纯文本格式"),
        (r'\\mathrm\{([A-Z])\}_\{(\d+)\s*-\s*(\d+)\}\\mathrm\{([A-Z])\}_(\d+)', r'\1\2-\3\4\5', "将\\mathrm范围下标公式转换为纯文本格式"),
        # 21. 单位格式转换
        (r'\\mathrm\{mg\s*/\s*m\^2\}', r'mg/m²', "将\\mathrm{mg / m^2}转换为纯文本格式"),
        (r'\\mathrm\{mg\s*/\s*kg\}', r'mg/kg', "将\\mathrm{mg / kg}转换为纯文本格式"),
        (r'\\mathrm\{mg\s*/\s*d\}', r'mg/d', "将\\mathrm{mg / d}转换为纯文本格式"),
        (r'\\mathrm\{mg\}', r'mg', "将\\mathrm{mg}转换为纯文本格式"),
        # 22. 其他公式转换
        (r'\\mathrm\{([A-Z])\}\s*\\geqslant\s*(\d+(?:\.\d+)?)\\mathrm\{([a-z]+)\}', r'\1 ≥ \2\3', "将\\mathrm+\\geqslant+\\mathrm公式转换为纯文本格式"),
        (r'\\leqslant\s*(\d+(?:\.\d+)?)\\mathrm\{([a-z]+)\}', r'≤ \1\2', "将\\leqslant+\\mathrm公式转换为纯文本格式"),
        (r'\\mathrm\{([A-Z])\}_(\d+)', r'\1\2', "将\\mathrm字母下标转换为纯文本格式"),
        (r'\\mathrm\{([A-Z]{2,})\}', r'\1', "将多个字母\\mathrm格式转换为纯文本格式"),
        (r'\\mathrm\{([A-Z])\}', r'\1', "将单独\\mathrm字母转换为纯文本格式"),
        (r'\\geqslant\s*(\d+(?:\.\d+)?)', r'≥\1', "将\\geqslant转换为纯文本格式"),
        (r'\\leqslant\s*(\d+(?:\.\d+)?)', r'≤\1', "将\\leqslant转换为纯文本格式"),
        (r'\\pm', r'±', "将\\pm转换为纯文本格式"),
        (r'\\mp', r'∓', "将\\mp转换为纯文本格式"),
        (r'\\%', r'%', "将\\%转换为纯文本格式"),
        (r'\\sim', r'~', "将\\sim转换为纯文本格式"),
        # 23. 混合格式TNM处理
        (r'([TNM])(\d+)([TNM])_\{(\d+)\s*-\s*(\d+)\}', r'\1\2\3\4-\5', "将混合格式TNM范围下标转换为纯文本格式"),
        (r'([TNM])_\{(\d+)\s*-\s*(\d+)\}', r'\1\2-\3', "将字母范围下标转换为纯文本格式"),
    ]
    
    # 应用公式修复规则（按顺序，每个规则可能应用多次直到没有匹配）
    for pattern, replacement, description in formula_rules:
        max_iterations = 10  # 防止无限循环
        iteration = 0
        total_fixed = 0
        
        while iteration < max_iterations:
            matches = re.findall(pattern, fixed_content)
            if not matches:
                break
            fixed_content = re.sub(pattern, replacement, fixed_content)
            total_fixed += len(matches)
            iteration += 1
        
        if total_fixed > 0:
            fix_stats[description] = total_fixed
    
    return fixed_content, fix_stats


def convert_simple_html_table_to_markdown(html_table: str) -> str:
    """
    将简单HTML表格转换为Markdown表格格式
    
    简单表格定义：
    - 无rowspan属性（无跨行合并）
    - 无colspan属性（无跨列合并）
    - 表格结构规整，每行单元格数量一致
    
    :param html_table: HTML表格字符串
    :return: Markdown格式的表格字符串，如果转换失败则返回原始HTML表格
    """
    # 检查是否包含rowspan或colspan（复杂表格，不处理）
    if re.search(r'rowspan\s*=', html_table, re.IGNORECASE) or \
       re.search(r'colspan\s*=', html_table, re.IGNORECASE):
        return html_table
    
    # 提取表格内容（使用更健壮的正则表达式）
    table_match = re.search(r'<table[^>]*>(.*?)</table>', html_table, re.DOTALL | re.IGNORECASE)
    if not table_match:
        return html_table
    
    table_content = table_match.group(1)
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', table_content, re.DOTALL | re.IGNORECASE)
    if not rows:
        return html_table
    
    markdown_rows = []
    num_columns = None
    
    for i, row in enumerate(rows):
        cells = re.findall(r'<td[^>]*>(.*?)</td>', row, re.DOTALL | re.IGNORECASE)
        if not cells:
            continue
        
        if num_columns is None:
            num_columns = len(cells)
        elif len(cells) != num_columns:
            return html_table  # 列数不一致，返回原始表格
        
        cleaned_cells = []
        for cell in cells:
            # 清理HTML标签并处理内容
            cell_text = re.sub(r'<[^>]+>', '', cell).strip()
            cell_text = re.sub(r'[ \t]+', ' ', cell_text)
            cell_text = cell_text.replace('\n', ' ')  # 统一处理换行符
            cell_text = cell_text.replace('|', '\\|')  # 转义Markdown管道符
            cleaned_cells.append(cell_text if cell_text else ' ')
        
        markdown_row = '| ' + ' | '.join(cleaned_cells) + ' |'
        markdown_rows.append(markdown_row)
        
        if i == 0:
            separator = '| ' + ' | '.join(['---'] * num_columns) + ' |'
            markdown_rows.append(separator)
    
    return '\n'.join(markdown_rows)


def convert_html_tables_in_content(content: str) -> Tuple[str, Dict[str, int]]:
    """
    将内容中的所有简单HTML表格转换为Markdown表格
    
    :param content: 包含HTML表格的文本内容
    :return: (转换后的内容, 转换统计)
    """
    fixed_content = content
    convert_stats = {}
    
    # 使用更健壮的表格匹配正则
    table_pattern = r'<table[^>]*>.*?</table>'
    tables = re.findall(table_pattern, fixed_content, re.DOTALL | re.IGNORECASE)
    
    converted_count = 0
    skipped_count = 0
    
    for table in tables:
        if re.search(r'rowspan\s*=', table, re.IGNORECASE) or \
           re.search(r'colspan\s*=', table, re.IGNORECASE):
            skipped_count += 1
            continue
        
        markdown_table = convert_simple_html_table_to_markdown(table)
        if markdown_table != table:
            fixed_content = fixed_content.replace(table, markdown_table, 1)
            converted_count += 1
    
    if converted_count > 0:
        convert_stats['转换简单HTML表格为Markdown表格'] = converted_count
    if skipped_count > 0:
        convert_stats['跳过复杂表格（包含rowspan/colspan）'] = skipped_count
    
    return fixed_content, convert_stats


def fix_ocr_errors(content: str) -> Tuple[str, Dict[str, int]]:
    """
    修复OCR错误
    :param content: 原始内容
    :return: (修复后的内容, 修复统计)
    """
    fixed_content = content
    fix_stats = {}
    
    # 1. 修复公式错误
    fixed_content, formula_stats = fix_formula_errors(fixed_content)
    fix_stats.update(formula_stats)
    
    # 2. 转换简单HTML表格为Markdown表格
    fixed_content, table_stats = convert_html_tables_in_content(fixed_content)
    fix_stats.update(table_stats)
    
    # 3. 修复其他常见错误
    fix_rules = [
        # 修复竖线OCR错误：|A、|B期 -> IA、IB期
        (r'#\s*(\d+\.\d+)\s*\|A、\|B期', r'# \1 IA、IB期', "修复标题中的竖线OCR错误：|A、|B期"),
        (r'\|A、\|B期', r'IA、IB期', "修复竖线OCR错误：|A、|B期"),
        (r'(?<!\|)\|([A-D])期(?!\|)', r'I\1期', "修复竖线OCR错误：|X期（X为A-D）"),
        
        # 修复"产术"OCR错误
        (r'#\s*产术(ⅢA|ⅢB|III[AB]|期)', r'# 可手术\1', "修复标题中的产术OCR错误"),
        (r'或产术(ⅢA|ⅢB|III[AB]|期)', r'或可手术\1', "修复'或产术'OCR错误"),
        (r'产术(ⅢA|ⅢB|III[AB]|期)', r'可手术\1', "修复产术OCR错误"),
        
        # 修复章节标题格式
        (r'#\s+(\d)', r'# \1', "修复章节标题格式"),
        
        # 修复星号周围的多余空格
        (r'(\w)\s*\*\s*(\w)', r'\1*\2', "修复星号周围的多余空格"),
        
        # 修复连续空格
        (r' {2,}', ' ', "修复连续空格"),
        
        # 修复行尾空格
        (r' +$', '', "修复行尾空格"),
        
        # 修复行首空格（仅对非标题行）
        (r'^(?!#)( +)', '', "修复行首空格"),
        
        # 修复表格中的多余换行
        (r'(\|</td></tr>)\s*(<tr><td>)', r'\1\2', "修复表格中的多余换行"),
        
        # 修复HTML表格属性rowspan的值不应该使用引号
        (r'rowspan="(\d+)"', r'rowspan=\1', "修复rowspan属性引号错误"),
    ]
    
    # 应用修复规则
    for pattern, replacement, description in fix_rules:
        count = len(re.findall(pattern, fixed_content))
        if count > 0:
            fixed_content = re.sub(pattern, replacement, fixed_content)
            fix_stats[description] = count
    
    return fixed_content, fix_stats


def generate_fix_rules_report(errors: List[Tuple[str, str, int]]) -> str:
    """
    生成修复规则报告
    :param errors: 错误列表
    :return: 修复规则报告
    """
    report = "# OCR识别错误修复规则\n\n"
    report += "本文档记录了在处理OCR识别的Markdown文件过程中发现的系统性错误及其修复规则。\n\n"
    
    report += "## 识别到的错误类型\n\n"
    
    for i, (pattern, replacement, count) in enumerate(errors, 1):
        report += f"{i}. **错误模式**: `{pattern}`\n"
        report += f"   **修复规则**: `{replacement}`\n"
        report += f"   **出现次数**: {count}\n\n"
    
    report += "## 修复规则说明\n\n"
    report += "1. 数学公式修复：去除公式中的多余空格和格式标记\n"
    report += "2. 数字范围修复：规范数字范围表示（如1~3期）\n"
    report += "3. 标题格式修复：统一章节标题的格式\n"
    report += "4. 特殊字符修复：规范星号等特殊字符的使用\n"
    report += "5. 空格修复：去除多余的连续空格、行首和行尾空格\n"
    report += "6. 表格修复：修复表格中的格式错误\n\n"
    
    return report


def process_file(input_path: str, output_path: str, rules_path: str) -> None:
    """
    处理单个文件
    :param input_path: 输入文件路径
    :param output_path: 输出文件路径
    :param rules_path: 修复规则文件路径
    """
    print(f"处理文件: {input_path}")
    
    # 读取文件内容
    content = read_document(input_path)
    
    # 识别OCR错误
    errors = identify_ocr_errors(content)
    
    # 生成修复规则报告
    if not os.path.exists(rules_path):
        rules_report = generate_fix_rules_report(errors)
        save_document(rules_path, rules_report)
    
    # 修复OCR错误
    fixed_content, fix_stats = fix_ocr_errors(content)
    
    # 保存修复后的内容
    save_document(output_path, fixed_content)
    
    # 输出统计信息
    print(f"  修复统计: {fix_stats}")
    print(f"  修复完成: {output_path}")


def main():
    """
    主函数
    """
    # 配置参数
    input_dir = r'E:\workspace\LLM_workspace\rag_data_process\pro_data_no_citation'
    output_dir = r'E:\workspace\LLM_workspace\rag_data_process\pro_data_no_citation_fix'
    rules_file = r'E:\workspace\LLM_workspace\rag_data_process\OCR识别错误修复规则.md'
    
    print("开始处理OCR识别错误修复...")
    
    # 创建输出目录
    create_output_directory(output_dir)
    
    # 获取所有Markdown文件
    md_files = [f for f in os.listdir(input_dir) if f.endswith('.md')]
    
    print(f"找到 {len(md_files)} 个Markdown文件需要处理")
    
    # 处理每个文件
    for filename in md_files:
        input_path = os.path.join(input_dir, filename)
        output_path = os.path.join(output_dir, filename)
        process_file(input_path, output_path, rules_file)
    
    print(f"OCR识别错误修复完成！")
    print(f"修复后的文件保存在: {output_dir}")
    print(f"修复规则保存在: {rules_file}")


if __name__ == "__main__":
    main()