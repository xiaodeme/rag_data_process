#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OCR识别错误修复脚本
用于分析和修复OCR识别产生的字符和格式错误
"""

import os
import re
from typing import Dict, List, Tuple

# 导入合并同名章节功能
try:
    # 尝试直接导入（当从项目根目录执行 python src/ocr_fix.py 时）
    from merge_continued_sections import merge_markdown_sections, revert_markdown_tables_in_continued_sections
except ImportError:
    try:
        # 尝试相对导入（当从src目录执行时）
        from .merge_continued_sections import merge_markdown_sections, revert_markdown_tables_in_continued_sections
    except ImportError:
        try:
            # 尝试添加src目录到路径后导入（当从其他位置执行时）
            import sys
            current_dir = os.path.dirname(os.path.abspath(__file__))
            if current_dir not in sys.path:
                sys.path.insert(0, current_dir)
            from merge_continued_sections import merge_markdown_sections, revert_markdown_tables_in_continued_sections
        except ImportError:
            merge_markdown_sections = None
            revert_markdown_tables_in_continued_sections = None

# 导入统一罗马字符功能
try:
    from normalize_roman_chars import normalize_roman_characters
except ImportError:
    try:
        from .normalize_roman_chars import normalize_roman_characters
    except ImportError:
        try:
            import sys
            current_dir = os.path.dirname(os.path.abspath(__file__))
            if current_dir not in sys.path:
                sys.path.insert(0, current_dir)
            from normalize_roman_chars import normalize_roman_characters
        except ImportError:
            normalize_roman_characters = None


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
    
    # 常见的OCR错误模式
    ocr_patterns = [
        # 数学符号错误
        (r'\$(\s*)\\mathrm\{(.*?)\}(\s*)\\mathrm\{(.*?)\}(\s*)\\mathrm\{(.*?)\}\$', r'$\1\2\3\4\5\6$', "数学符号中的多余空格"),
        # 表格中的错误
        (r'(\d)\s*~\s*(\d)', r'\1~\2', "数字范围中的多余空格"),
        # 章节编号错误
        (r'#\s+(\d)', r'# \1', "章节标题中的格式错误"),
        # 特殊字符错误
        (r'(\w)\*(\w)', r'\1*\2', "星号周围的多余空格"),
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
    根据公式转换分析结果实现
    :param content: 原始内容
    :return: (修复后的内容, 修复统计)
    """
    fixed_content = content
    fix_stats = {}
    
    # 定义公式修复规则（根据公式转换分析结果，按优先级顺序）
    # 目标：将所有公式转换为纯文本格式
    formula_rules = [
        # 0. 处理 \(...\) 格式的LaTeX行内公式（最高优先级，先处理）
        #    先统一格式：将 \(...\) 转换为 $...$，以便后续规则处理
        (r'\\\(', r'$', "将\\(转换为$"),
        (r'\\\)', r'$', "将\\)转换为$"),
        # 1. OCR错误：parallel符号被误识别为III（最高优先级，先处理）
        #   匹配 $\parallel \parallel \mathbf{A}$ 或 $\parallel \parallel \mathbf{B}(...)$
        (r'\$\\parallel\s*\\parallel\s*\\mathbf\{([AB])\}([^$]*?)\$', r'$\\mathrm{III}\\mathrm{\1}\2$', "修复parallel符号OCR错误"),
        # 2. 格式统一：\mathbf -> \mathrm (处理所有\mathbf，包括在$...$内外的)
        #   先处理完整的公式中的\mathbf
        (r'\$([^$]*?)\\mathbf\{([TNM])\}_(\d+)([^$]*?)\$', r'$\1\\mathrm{\2}_\3\4$', "统一公式中的\\mathbf格式"),
        #   最后处理单独的\mathbf（不在公式标记中的）
        (r'\\mathbf\{([TNM])\}_(\d+)', r'\\mathrm{\1}_\2', "统一公式格式：\\mathbf -> \\mathrm"),
        # 2.1. 格式统一：\mathsf -> \mathrm (处理所有\mathsf，包括在$...$内外的)
        #   先处理完整的公式中的\mathsf
        (r'\$([^$]*?)\\mathsf\{([^}]+)\}([^$]*?)\$', r'$\1\\mathrm{\2}\3$', "统一公式中的\\mathsf格式"),
        #   最后处理单独的\mathsf（不在公式标记中的）
        (r'\\mathsf\{([^}]+)\}', r'\\mathrm{\1}', "统一公式格式：\\mathsf -> \\mathrm"),
        # 3. 将罗马数字+字母公式转换为纯文本格式（$\mathrm{III}\mathrm{A}$ -> IIIA）
        #   匹配 $\mathrm{罗马数字}\mathrm{字母}$ 格式（包括后面可能有括号的情况）
        (r'\$\\mathrm\{([IVX]+)\}\\mathrm\{([A-Z])\}([^$]*?)\$', r'\1\2\3', "将罗马数字+字母公式转换为纯文本格式"),
        #   匹配 $\mathrm{字母}_数字$ 格式（如 $\mathrm{N}_2$ -> N2）
        (r'\$\\mathrm\{([A-Z])\}_(\d+)\$', r'\1\2', "将字母+下标公式转换为纯文本格式"),
        # 4. 将TNM分期公式转换为纯文本格式（$\mathrm{T}_3\mathrm{N}_2\mathrm{M}_0$ -> T3N2M0）
        #   匹配 $\mathrm{T}_数字\mathrm{N}_数字\mathrm{M}_数字$ 格式（包括在括号内的情况）
        (r'\$\\mathrm\{T\}_(\d+)\\mathrm\{N\}_(\d+)\\mathrm\{M\}_(\d+)\$', r'T\1N\2M\3', "将TNM分期公式转换为纯文本格式"),
        #   匹配括号内的TNM公式：(\mathrm{T}_数字\mathrm{N}_数字\mathrm{M}_数字)
        (r'\(\\mathrm\{T\}_(\d+)\\mathrm\{N\}_(\d+)\\mathrm\{M\}_(\d+)\)', r'(T\1N\2M\3)', "将括号内TNM分期公式转换为纯文本格式"),
        # 5. 将\\mathrm格式的复杂公式转换为文本（如 $\mathrm{PS} = 0\sim 1$ -> PS = 0~1）
        #   匹配 $\mathrm{字母} = 数字\sim 数字$ 格式
        (r'\$\\mathrm\{([A-Z]+)\}\s*=\s*(\d+)\\sim\s*(\d+)\$', r'\1 = \2~\3', "将\\mathrm等式范围公式转换为纯文本格式"),
        #   匹配 $\mathrm{字母}\sim 数字$ 格式
        (r'\$\\mathrm\{([A-Z]+)\}\\sim\s*(\d+)\$', r'\1~\2', "将\\mathrm范围公式转换为纯文本格式"),
        # 6. 处理 \mathrm 中的空格命令
        #    处理 \mathrm{\;字母} -> \mathrm{字母}（小写字母）
        (r'\\mathrm\{\\;\s*([a-z]+)\}', r'\\mathrm{\1}', "处理\\mathrm中的空格命令（\;小写字母）"),
        #    处理 \mathrm{~字母} -> \mathrm{字母}（大写字母，如 \mathrm{~N} -> \mathrm{N}）
        (r'\\mathrm\{~\s*([A-Z])\}', r'\\mathrm{\1}', "处理\\mathrm中的空格命令（~大写字母）"),
        # 7. 处理公式中的多余大括号（{字母} -> 字母，{数字} -> 数字）
        #    先处理复杂格式：$ {T}_{1\mathrm{b}} $ -> $T_1\mathrm{b}$
        (r'\$\s*\{([TNM])\}_\{(\d+)\\mathrm\{([a-z]+)\}\}\s*\$', r'$\1\2\3$', "处理带大括号的复杂公式格式"),
        #    再处理简单格式：$ {T}_{1} $ -> $T_1$ 或 $ {N}_{2} $ -> $N_2$
        (r'\$\s*\{([TNM])\}_\{(\d+)\}\s*\$', r'$\1\2$', "处理带大括号的简单公式格式"),
        # 8. 下标格式统一：去除多余大括号（\mathrm{T}_{3} -> \mathrm{T}_3）
        (r'\\mathrm\{([TNM])\}_\{(\d+)\}', r'\\mathrm{\1}_\2', "统一下标格式（去除大括号）"),
        # 9. 去除公式中的多余空格（\mathrm{T} \mathrm{N} -> \mathrm{T}\mathrm{N}）
        #   注意：这个规则只处理连续的\mathrm之间的空格
        (r'\\mathrm\{([^}]+)\}\s+\\mathrm\{([^}]+)\}', r'\\mathrm{\1}\\mathrm{\2}', "去除公式中的多余空格"),
        # 10. 修复数学公式中的多余空格（原有规则，处理特定格式）
        #   这个规则处理 $...\mathrm{...}...\mathrm{...}...\mathrm{...}$ 格式中的多余空格
        #   注意：只在确实有多余空格时才应用（如 $ \mathrm{T} \mathrm{N} \mathrm{M}$ -> $\mathrm{T}\mathrm{N}\mathrm{M}$）
        (r'\$(\s+)\\mathrm\{(.*?)\}(\s+)\\mathrm\{(.*?)\}(\s+)\\mathrm\{(.*?)\}\$', r'$\\mathrm{\2}\\mathrm{\4}\\mathrm{\6}$', "修复数学公式中的多余空格"),
        # 11. 将数字×数字公式转换为纯文本格式（$787\times 1092$ -> 787×1092）
        #   注意：必须在兜底规则之前处理，确保\\times被正确转换
        (r'\$(\d+)\\times\s*(\d+)\$', r'\1×\2', "将数字×数字公式转换为纯文本格式"),
        # 12. 将百分比公式转换为纯文本格式（$20\%$ -> 20%）
        (r'\$(\d+(?:\.\d+)?)\\%\$', r'\1%', "将百分比公式转换为纯文本格式"),
        # 13. 将纯字母公式转换为纯文本格式（$ALK$ -> ALK）
        (r'\$([A-Z]{2,})\$', r'\1', "将纯字母公式转换为纯文本格式"),
        # 14. 将等式/不等式公式转换为纯文本格式（$P = 0.004$ -> P = 0.004）
        (r'\$([A-Z])\s*=\s*([0-9.]+)\$', r'\1 = \2', "将等式公式转换为纯文本格式"),
        (r'\$([A-Z])\s*<\s*([0-9.]+)\$', r'\1 < \2', "将小于不等式公式转换为纯文本格式"),
        (r'\$([A-Z])\s*>\s*([0-9.]+)\$', r'\1 > \2', "将大于不等式公式转换为纯文本格式"),
        # 15. 将范围公式转换为纯文本格式（$0 \sim 1$ -> 0~1）
        (r'\$(\d+(?:\.\d+)?)\s*\\sim\s*(\d+(?:\.\d+)?)\$', r'\1~\2', "将范围公式转换为纯文本格式"),
        # 16. 将运算符公式转换为纯文本格式（$+$ -> +）
        (r'\$([+\-*/])\$', r'\1', "将运算符公式转换为纯文本格式"),
        # 17. 将比较符号公式转换为纯文本格式（$\geqslant 30$ -> ≥30）
        (r'\$\\geqslant\s*(\d+(?:\.\d+)?)\$', r'≥\1', "将大于等于公式转换为纯文本格式"),
        (r'\$\\leqslant\s*(\d+(?:\.\d+)?)\$', r'≤\1', "将小于等于公式转换为纯文本格式"),
        # 18. 将复杂百分比公式转换为纯文本格式（$\geqslant 1\%$ -> ≥1%）
        (r'\$\\geqslant\s*(\d+(?:\.\d+)?)\\%\$', r'≥\1%', "将大于等于百分比公式转换为纯文本格式"),
        # 19. 将复杂等式公式转换为纯文本格式（$HR = 0.60$ -> HR = 0.60）
        (r'\$([A-Z]{2,})\s*=\s*([0-9.]+)\$', r'\1 = \2', "将复杂等式公式转换为纯文本格式"),
        # 20. 将复杂范围公式转换为纯文本格式（$95\% CI 6.8\% \sim 26.7\%$ -> 95% CI 6.8%~26.7%）
        (r'\$(\d+(?:\.\d+)?)\\%\s+CI\s+(\d+(?:\.\d+)?)\\%\s*\\sim\s*(\d+(?:\.\d+)?)\\%\$', r'\1% CI \2%~\3%', "将复杂范围百分比公式转换为纯文本格式"),
        # 21. 将上标公式转换为纯文本格式（$^+$ -> +）
        (r'\$\^([+\-])\$', r'\1', "将上标运算符公式转换为纯文本格式"),
        # 22. 处理剩余的\\mathrm格式公式（如 $\mathrm{II}\sim \mathrm{III}$ -> II~III）
        (r'\$\\mathrm\{([IVX]+)\}\\sim\s*\\mathrm\{([IVX]+)\}\$', r'\1~\2', "将\\mathrm罗马数字范围公式转换为纯文本格式"),
        # 23. 处理剩余的\\mathrm格式公式（如 $\mathrm{N}_{1 - 2}$ -> N1-2）
        (r'\$\\mathrm\{([A-Z])\}_\{(\d+)\s*-\s*(\d+)\}\$', r'\1\2-\3', "将\\mathrm范围下标公式转换为纯文本格式"),
        # 24. 最后处理所有剩余的简单公式（去除$符号，保留内容）
        #   注意：这个规则应该放在最后，作为兜底规则
        (r'\$([^$]+)\$', r'\1', "将剩余公式转换为纯文本格式（去除$符号）"),
        # 25. 处理不在$...$标记内的LaTeX公式（在兜底规则处理$符号之后）
        #    先处理双反斜杠格式：{T}_{1\\mathrm{a}} -> {T}_{1\mathrm{a}}
        (r'\{([TNM])\}_\{(\d+)\\\\mathrm\{([a-z]+)\}\}', r'{\1}_{\2\\mathrm{\3}}', "处理双反斜杠格式"),
        #    处理嵌套的\mathrm公式：\mathrm{T}_{1\mathrm{a}}\mathrm{N}_0 -> T1aN0
        (r'\\mathrm\{([A-Z])\}_\{(\d+)\\mathrm\{([a-z]+)\}\}\\mathrm\{([A-Z])\}_(\d+)', r'\1\2\3\4\5', "将嵌套\\mathrm下标公式转换为纯文本格式"),
        #    处理范围下标：\mathrm{T}_{1 - 2}\mathrm{N}_2 -> T1-2N2
        (r'\\mathrm\{([A-Z])\}_\{(\d+)\s*-\s*(\d+)\}\\mathrm\{([A-Z])\}_(\d+)', r'\1\2-\3\4\5', "将\\mathrm范围下标公式转换为纯文本格式"),
        #    处理单独的\mathrm公式：\mathrm{T} \geqslant 4\mathrm{cm} -> T ≥ 4cm
        (r'\\mathrm\{([A-Z])\}\s*\\geqslant\s*(\d+(?:\.\d+)?)\\mathrm\{([a-z]+)\}', r'\1 ≥ \2\3', "将\\mathrm+\\geqslant+\\mathrm公式转换为纯文本格式"),
        #    处理 \leqslant 2\mathrm{cm} -> ≤ 2cm
        (r'\\leqslant\s*(\d+(?:\.\d+)?)\\mathrm\{([a-z]+)\}', r'≤ \1\2', "将\\leqslant+\\mathrm公式转换为纯文本格式"),
        #    处理 \mathrm{多个字母}_{数字 - 数字} -> 字母数字-数字（如 \mathrm{pN}_{0 - 1} -> pN0-1）
        #    注意：必须在简单下标规则之前，确保范围下标优先匹配
        (r'\\mathrm\{([A-Z]+)\}_\{(\d+)\s*-\s*(\d+)\}', r'\1\2-\3', "将\\mathrm多个字母_{数字-数字}转换为纯文本格式"),
        #    处理 \mathrm{字母}_数字 -> 字母数字（如 \mathrm{N}_0 -> N0）
        (r'\\mathrm\{([A-Z])\}_(\d+)', r'\1\2', "将\\mathrm字母下标转换为纯文本格式"),
        #    处理多个字母的\mathrm格式：\mathrm{PS} -> PS（如 \mathrm{PS} = 2 -> PS = 2）
        (r'\\mathrm\{([A-Z]{2,})\}', r'\1', "将多个字母\\mathrm格式转换为纯文本格式"),
        #    处理单独的 \mathrm{字母} -> 字母（如 \mathrm{T} -> T）
        (r'\\mathrm\{([A-Z])\}', r'\1', "将单独\\mathrm字母转换为纯文本格式"),
        #    处理带大括号的公式（优先处理，因为格式更复杂）：{T}_{1\mathrm{b}} -> T1b, {N}_{2} -> N2
        (r'\{([TNM])\}_\{(\d+)\\mathrm\{([a-z]+)\}\}', r'\1\2\3', "将{T}_{数字\mathrm{字母}}转换为纯文本格式"),
        (r'\{([TNM])\}_\{(\d+)\}', r'\1\2', "将{T}_{数字}转换为纯文本格式"),
        #    处理不在公式标记内的下划线公式：T_x -> Tx, T_0 -> T0, T_{is} -> Tis, T_{1a} -> T1a
        #    注意：这些规则会处理表格中的内容，确保所有公式都被转换
        (r'([TNM])_\{(\d+)([a-z]+)\}', r'\1\2\3', "将字母_{数字小写字母}转换为纯文本格式（如T_{1a} -> T1a）"),
        (r'([TNM])_\{([a-z]+)\}', r'\1\2', "将字母_{小写字母}转换为纯文本格式（如T_{is} -> Tis）"),
        (r'([TNM])_([a-z]+)', r'\1\2', "将字母_小写字母转换为纯文本格式（如T_x -> Tx）"),
        (r'([TNM])_(\d+)', r'\1\2', "将字母_数字转换为纯文本格式（如T_0 -> T0）"),
        #    处理单位格式：\mathrm{cm} -> cm
        (r'\\mathrm\{cm\}', r'cm', "将\\mathrm{cm}转换为纯文本格式"),
        #    处理 \geqslant 数字 -> ≥数字
        (r'\\geqslant\s*(\d+(?:\.\d+)?)', r'≥\1', "将\\geqslant转换为纯文本格式"),
        #    处理 \leqslant 数字 -> ≤数字
        (r'\\leqslant\s*(\d+(?:\.\d+)?)', r'≤\1', "将\\leqslant转换为纯文本格式"),
        #    处理 \pm -> ±（正负号）
        (r'\\pm', r'±', "将\\pm转换为纯文本格式"),
        #    处理 \mp -> ∓（负正号）
        (r'\\mp', r'∓', "将\\mp转换为纯文本格式"),
        #    处理不在$...$内的\%符号 -> %（如 < 10\% -> < 10%）
        (r'\\%', r'%', "将\\%转换为纯文本格式"),
        #    处理 \sim -> ~（波浪号，用于表示范围）
        (r'\\sim', r'~', "将\\sim转换为纯文本格式"),
        #    处理混合格式的TNM分期范围下标：T4N_{0-1} -> T4N0-1
        #    匹配：字母数字字母_{数字-数字}（如 T4N_{0-1} -> T4N0-1）
        (r'([TNM])(\d+)([TNM])_\{(\d+)\s*-\s*(\d+)\}', r'\1\2\3\4-\5', "将混合格式TNM范围下标转换为纯文本格式"),
        #    处理单独的字母范围下标：N_{0-1} -> N0-1（如 N_{0-1} -> N0-1）
        (r'([TNM])_\{(\d+)\s*-\s*(\d+)\}', r'\1\2-\3', "将字母范围下标转换为纯文本格式"),
        #    处理带空格和字母的范围下标：T_{1 - 2b} -> T1-2b
        (r'([TNM])_\{(\d+)\s*-\s*(\d+)([a-z]+)\}', r'\1\2-\3\4', "将字母_{数字-数字字母}转换为纯文本格式"),
        #    处理使用~的范围下标：N_{0~1} -> N0~1
        (r'([TNM])_\{(\d+)\s*~\s*(\d+)\}', r'\1\2~\3', "将字母_{数字~数字}转换为纯文本格式"),
        #    处理单位格式：\mathrm{mg / m^2} -> mg/m²
        (r'\\mathrm\{mg\s*/\s*m\^2\}', r'mg/m²', "将\\mathrm{mg / m^2}转换为纯文本格式"),
        #    处理单位格式：\mathrm{mg / kg} -> mg/kg
        (r'\\mathrm\{mg\s*/\s*kg\}', r'mg/kg', "将\\mathrm{mg / kg}转换为纯文本格式"),
        #    处理单位格式：\mathrm{mg / d} -> mg/d
        (r'\\mathrm\{mg\s*/\s*d\}', r'mg/d', "将\\mathrm{mg / d}转换为纯文本格式"),
        #    处理单独的mg单位：\mathrm{mg} -> mg（注意：必须在处理单独字母之前）
        (r'\\mathrm\{mg\}', r'mg', "将\\mathrm{mg}转换为纯文本格式"),
        #    处理单位格式：\mathrm{Gy} -> Gy
        (r'\\mathrm\{Gy\}', r'Gy', "将\\mathrm{Gy}转换为纯文本格式"),
        #    处理带数字的单位：37.5\mathrm{Gy} -> 37.5Gy
        (r'(\d+(?:\.\d+)?)\\mathrm\{Gy\}', r'\1Gy', "将数字\\mathrm{Gy}转换为纯文本格式"),
        #    处理带斜杠的公式：\mathrm{ⅢA / N_{2}} -> ⅢA/N2
        #    注意：需要先处理\mathrm中的内容，再处理斜杠
        (r'\\mathrm\{([^}]+)\s*/\s*([A-Z])\}_\{(\d+)\}', r'\1/\2\3', "将\\mathrm{.../字母}_{数字}转换为纯文本格式"),
        (r'\\mathrm\{([^}]+)\}\s*/\s*([A-Z])_\{(\d+)\}', r'\1/\2\3', "将\\mathrm{...}/字母_数字转换为纯文本格式"),
        #    处理带空格的公式：\mathrm{Ⅲ - N2} -> Ⅲ-N2
        (r'\\mathrm\{([^}]+)\s*-\s*([A-Z]\d+)\}', r'\1-\2', "将\\mathrm{...-字母数字}转换为纯文本格式"),
        (r'\\mathrm\{([^}]+)\}\s*-\s*([A-Z]\d+)', r'\1-\2', "将\\mathrm{...}-字母数字转换为纯文本格式"),
        #    处理带加号的公式：\mathrm{ALK + } -> ALK+
        (r'\\mathrm\{([A-Z]+)\s*\+\s*\}', r'\1+', "将\\mathrm{字母 + }转换为纯文本格式"),
        #    处理带减号的公式：\mathrm{PD - L1} -> PD-L1
        (r'\\mathrm\{([A-Z]+)\s*-\s*([A-Z0-9]+)\}', r'\1-\2', "将\\mathrm{字母-字母}转换为纯文本格式"),
        #    处理\left和\right：\left（{T3{\mathrm{\;N}}_{2}M0}\right） -> (T3N2M0)
        #    注意：需要处理嵌套的大括号和\mathrm
        (r'\\left[（(]\s*\{([^}]+)\}\\right[）)]', r'(\1)', "将\\left和\\right格式转换为括号"),
        #    处理带大括号的复杂格式：{T}_{3 - 4}{\mathrm{\;N}}_{1} -> T3-4N1
        #    先处理简单的：{T}_{3 - 4} -> T3-4
        (r'\{([TNM])\}_\{(\d+)\s*-\s*(\d+)\}', r'\1\2-\3', "将{T}_{数字-数字}转换为纯文本格式"),
        #    再处理复杂的：{T}_{3 - 4}{\mathrm{\;N}}_{1} -> T3-4N1（需要分步处理）
    ]
    
    # 应用公式修复规则（按顺序，每个规则可能应用多次直到没有匹配）
    # 优化：减少不必要的循环，提高性能
    for idx, (pattern, replacement, description) in enumerate(formula_rules):
        # 多次应用直到没有更多匹配
        max_iterations = 10  # 防止无限循环
        iteration = 0
        total_fixed = 0
        
        while iteration < max_iterations:
            # 优化：使用re.subn一次性完成替换和计数，避免两次扫描，提高性能
            new_content, count = re.subn(pattern, replacement, fixed_content)
            if count == 0:
                break
            fixed_content = new_content
            total_fixed += count
            iteration += 1
        
        # 记录修复次数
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
    - 单元格内容可能包含换行符和特殊字符
    
    实现思路：
    1. 使用正则表达式提取表格内容（不依赖完整HTML文档结构）
    2. 使用多行匹配（re.DOTALL）处理跨行的表格内容
    3. 提取所有行（<tr>...</tr>）和单元格（<td>...</td>）
    4. 清理单元格内容：
       - 去除HTML标签（保留内容）
       - 处理换行符（多个连续换行/空格转换为单个空格，或保留为<br>）
       - 转义Markdown特殊字符（|需要转义为\\|）
    5. 构建Markdown表格：
       - 第一行为表头
       - 第二行为分隔符（---）
       - 后续行为数据行
    6. 处理空单元格（<td></td>转换为空格）
    
    注意：
    - 此函数不处理包含rowspan或colspan的复杂表格
    - 如果表格包含rowspan/colspan，将返回原始HTML表格
    - 单元格内容中的换行符会被转换为空格（如需保留换行，可使用<br>）
    
    :param html_table: HTML表格字符串（可以是完整的<table>...</table>或部分表格内容）
    :return: Markdown格式的表格字符串，如果转换失败则返回原始HTML表格
    """
    import re
    
    # 检查是否包含rowspan或colspan（复杂表格，不处理）
    if re.search(r'rowspan\s*=', html_table, re.IGNORECASE) or \
       re.search(r'colspan\s*=', html_table, re.IGNORECASE):
        # 包含rowspan或colspan，返回原始表格
        return html_table
    
    # 提取表格内容（支持跨行）
    table_match = re.search(r'<table[^>]*>(.*?)</table>', html_table, re.DOTALL | re.IGNORECASE)
    if not table_match:
        # 如果没有完整的table标签，尝试直接处理内容
        table_content = html_table
    else:
        table_content = table_match.group(1)
    
    # 提取所有行（支持跨行内容）
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', table_content, re.DOTALL | re.IGNORECASE)
    if not rows:
        return html_table
    
    markdown_rows = []
    num_columns = None
    
    for i, row in enumerate(rows):
        # 提取单元格（支持跨行内容）
        cells = re.findall(r'<td[^>]*>(.*?)</td>', row, re.DOTALL | re.IGNORECASE)
        
        if not cells:
            continue
        
        # 检查列数一致性（简单表格要求每行列数相同）
        if num_columns is None:
            num_columns = len(cells)
        elif len(cells) != num_columns:
            # 列数不一致，可能是复杂表格，返回原始表格
            return html_table
        
        # 清理单元格内容
        cleaned_cells = []
        for cell in cells:
            # 去除HTML标签（保留文本内容）
            cell_text = re.sub(r'<[^>]+>', '', cell)
            # 处理换行符：将换行符转换为<br>标签（保留在Markdown中显示为换行）
            # 或者转换为空格（根据需求选择）
            # 这里选择转换为<br>，以便在Markdown中显示换行
            cell_text = cell_text.replace('\n', '<br>')
            # 处理多余空格：多个连续空格转换为单个空格（但保留<br>）
            cell_text = re.sub(r'[ \t]+', ' ', cell_text)
            # 去除首尾空格
            cell_text = cell_text.strip()
            # 转义Markdown特殊字符：
            # 1. 先转义反斜杠（避免与后续转义冲突）
            cell_text = cell_text.replace('\\', '\\\\')
            # 2. 再转义管道符（|需要转义为\|）
            cell_text = cell_text.replace('|', '\\|')
            # 空单元格用空格表示
            cleaned_cells.append(cell_text if cell_text else ' ')
        
        # 构建Markdown行
        markdown_row = '| ' + ' | '.join(cleaned_cells) + ' |'
        markdown_rows.append(markdown_row)
        
        # 第一行后添加分隔符
        if i == 0:
            separator = '| ' + ' | '.join(['---'] * num_columns) + ' |'
            markdown_rows.append(separator)
    
    if not markdown_rows:
        return html_table
    
    return '\n'.join(markdown_rows)


def convert_html_tables_in_content(content: str) -> Tuple[str, Dict[str, int]]:
    """
    将内容中的所有简单HTML表格转换为Markdown表格
    
    特殊规则：
    1. 如果章节中存在任何复杂表格（包含rowspan/colspan），
       则该章节的所有表格（包括简单表格）都不转换为Markdown格式。
    
    :param content: 包含HTML表格的文本内容
    :return: (转换后的内容, 转换统计)
    """
    import re
    
    fixed_content = content
    convert_stats = {}
    
    # 第一步：识别章节并检测哪些章节包含复杂表格
    # 章节标题模式：以 # 开头的行（Markdown标题）
    sections = []
    
    md_title_pattern = r'^#+\s+[^\n]+'
    for match in re.finditer(md_title_pattern, content, re.MULTILINE):
        line = match.group(0).strip()
        if line and line != '#':
            sections.append({
                'start': match.start(),
                'title': line,
                'end': None
            })
    
    # 按位置排序
    sections.sort(key=lambda x: x['start'])
    
    # 确定每个章节的结束位置（下一个章节的开始位置）
    for i in range(len(sections)):
        if i < len(sections) - 1:
            sections[i]['end'] = sections[i + 1]['start']
        else:
            sections[i]['end'] = len(content)
    
    # 第二步：检测每个章节是否包含复杂表格
    sections_with_complex_tables = set()
    table_pattern = r'<table[^>]*>.*?</table>'
    
    for section in sections:
        section_content = content[section['start']:section['end']]
        tables = re.findall(table_pattern, section_content, re.DOTALL | re.IGNORECASE)
        
        # 检查是否有复杂表格
        has_complex_table = False
        for table in tables:
            if re.search(r'rowspan\s*=', table, re.IGNORECASE) or \
               re.search(r'colspan\s*=', table, re.IGNORECASE):
                has_complex_table = True
                break
        
        if has_complex_table:
            sections_with_complex_tables.add(section['start'])
    
    # 第三步：转换表格，但跳过包含复杂表格的章节中的所有表格
    converted_count = 0
    skipped_count = 0
    
    # 查找所有HTML表格及其位置
    table_matches = list(re.finditer(table_pattern, fixed_content, re.DOTALL | re.IGNORECASE))
    
    # 从后往前处理，避免位置偏移
    for match in reversed(table_matches):
        table = match.group(0)
        table_start = match.start()
        table_end = match.end()
        
        # 检查这个表格属于哪个章节
        table_section_start = None
        for section in sections:
            if section['start'] <= table_start < section['end']:
                table_section_start = section['start']
                break
        
        # 如果表格所在的章节包含复杂表格，跳过所有表格转换
        if table_section_start in sections_with_complex_tables:
            skipped_count += 1
            continue
        
        # 不再转换表格为Markdown格式，保持HTML格式
        # 检查是否为简单表格（无rowspan/colspan）
        # if re.search(r'rowspan\s*=', table, re.IGNORECASE) or \
        #    re.search(r'colspan\s*=', table, re.IGNORECASE):
        #     # 复杂表格，跳过
        #     skipped_count += 1
        #     continue
        
        # # 转换为Markdown
        # markdown_table = convert_simple_html_table_to_markdown(table)
        
        # # 如果转换成功（返回的不是原始表格），则替换
        # if markdown_table != table:
        #     fixed_content = fixed_content[:table_start] + markdown_table + fixed_content[table_end:]
        #     converted_count += 1
        
        # 跳过所有表格转换，保持HTML格式
        skipped_count += 1
        continue
    
    if converted_count > 0:
        convert_stats['转换简单HTML表格为Markdown表格'] = converted_count
    if skipped_count > 0:
        convert_stats['跳过复杂表格（包含rowspan/colspan）'] = skipped_count
    
    return fixed_content, convert_stats


def normalize_title(title: str) -> str:
    """
    标准化标题文本，用于模糊匹配
    去除空格、统一全角半角字符等
    """
    # 去除首尾空格
    title = title.strip()
    # 去除所有空格
    title = title.replace(' ', '').replace('\t', '')
    # 统一全角半角字符
    title = title.replace('（', '(').replace('）', ')')
    title = title.replace('Ⅲ', 'III').replace('Ⅱ', 'II').replace('Ⅰ', 'I')
    return title


def extract_table_lines(content: str, start_pos: int, end_pos: int) -> List[str]:
    """
    从内容中提取表格行（支持Markdown和HTML表格）
    
    :param content: 文档内容
    :param start_pos: 开始位置
    :param end_pos: 结束位置
    :return: 表格行列表
    """
    table_content = content[start_pos:end_pos]
    lines = []
    
    # 提取Markdown表格行（以|开头）
    for line in table_content.split('\n'):
        stripped = line.strip()
        if stripped and stripped.startswith('|'):
            lines.append(line)
    
    # 如果没有Markdown表格，尝试提取HTML表格
    if not lines:
        # 查找HTML表格
        import re
        html_table_match = re.search(r'<table[^>]*>(.*?)</table>', table_content, re.DOTALL | re.IGNORECASE)
        if html_table_match:
            # HTML表格会在后续步骤中处理，这里先返回空
            # 实际应该转换为Markdown格式
            pass
    
    return lines


def extract_html_table(content: str, start_pos: int, end_pos: int) -> str:
    """
    提取HTML表格内容
    """
    table_content = content[start_pos:end_pos]
    import re
    html_table_match = re.search(r'<table[^>]*>.*?</table>', table_content, re.DOTALL | re.IGNORECASE)
    if html_table_match:
        return html_table_match.group(0)
    return ""


def is_complex_table(table_html: str) -> bool:
    """
    检查表格是否为复杂表格（包含rowspan或colspan）
    
    :param table_html: HTML表格字符串
    :return: 如果是复杂表格返回True，否则返回False
    """
    if not table_html:
        return False
    
    import re
    # 检查是否包含rowspan或colspan属性
    has_rowspan = bool(re.search(r'rowspan\s*=', table_html, re.IGNORECASE))
    has_colspan = bool(re.search(r'colspan\s*=', table_html, re.IGNORECASE))
    
    return has_rowspan or has_colspan


def fix_ocr_errors(content: str) -> Tuple[str, Dict[str, int]]:
    """
    修复OCR错误
    :param content: 原始内容
    :return: (修复后的内容, 修复统计)
    """
    fixed_content = content
    fix_stats = {}
    
    # 首先修复公式错误
    print("  正在修复公式错误...")
    fixed_content, formula_stats = fix_formula_errors(fixed_content)
    fix_stats.update(formula_stats)
    print(f"  公式修复完成，修复了 {sum(formula_stats.values())} 处")
    
    # 统一罗马字符为全角格式
    if normalize_roman_characters is not None:
        print("  正在统一罗马字符为全角格式...")
        fixed_content = normalize_roman_characters(fixed_content)
        print("  罗马字符统一完成")
    else:
        print("  警告：无法导入统一罗马字符功能，请确保 normalize_roman_chars.py 在正确位置")
    
    # 统一括号格式：将半角括号转换为全角括号（符合中文排版规范）
    print("  正在统一括号格式...")
    bracket_count = 0
    
    def normalize_brackets_in_line(line: str) -> str:
        """将行中的半角括号转换为全角括号，但避免HTML标签内的括号"""
        # 如果是章节标题（以#开头），直接转换所有半角括号
        if line.strip().startswith('#'):
            result = line.replace('(', '（').replace(')', '）')
            return result
        
        # 对于正文，需要避免HTML标签内的括号
        # 使用简单的方法：逐字符处理，跟踪是否在HTML标签内
        result = []
        in_html_tag = False
        i = 0
        while i < len(line):
            char = line[i]
            
            # 检查是否进入或离开HTML标签
            if char == '<':
                in_html_tag = True
                result.append(char)
            elif char == '>':
                in_html_tag = False
                result.append(char)
            elif char == '(' and not in_html_tag:
                result.append('（')
            elif char == ')' and not in_html_tag:
                result.append('）')
            else:
                result.append(char)
            
            i += 1
        
        return ''.join(result)
    
    # 逐行处理
    lines = fixed_content.split('\n')
    normalized_lines = []
    for line in lines:
        normalized_line = normalize_brackets_in_line(line)
        if normalized_line != line:
            bracket_count += line.count('(') + line.count(')')
        normalized_lines.append(normalized_line)
    
    fixed_content = '\n'.join(normalized_lines)
    if bracket_count > 0:
        fix_stats['统一括号格式'] = bracket_count
        print(f"  括号格式统一完成，转换了 {bracket_count} 个括号")
    else:
        print("  未找到需要转换的括号")
    
    # 处理同名章节的Markdown表格转换问题（在合并之前）
    # 需求：如果原章节包含复杂表格，续章节不应被转换为Markdown
    if revert_markdown_tables_in_continued_sections is not None:
        print("  正在检查同名章节的Markdown表格转换...")
        fixed_content, revert_count = revert_markdown_tables_in_continued_sections(fixed_content)
        if revert_count > 0:
            fix_stats['将续章节Markdown表格转换回HTML'] = revert_count
            print(f"  转换了 {revert_count} 个续章节的Markdown表格为HTML")
        else:
            print("  未找到需要转换的续章节Markdown表格")
    else:
        print("  警告：无法导入revert_markdown_tables_in_continued_sections函数")
    
    # 合并同名章节（仅markdown格式）
    if merge_markdown_sections is not None:
        print("  正在合并同名章节（仅markdown格式）...")
        fixed_content, merge_count = merge_markdown_sections(fixed_content)
        if merge_count > 0:
            fix_stats['合并同名章节'] = merge_count
            print(f"  同名章节合并完成，合并了 {merge_count} 个章节")
        else:
            print("  未找到需要合并的同名章节")
    else:
        print("  警告：无法导入合并同名章节功能，请确保 merge_continued_sections.py 在正确位置")
    
    # 定义其他修复规则
    fix_rules = [
        # 修复竖线OCR错误：|A、|B期 -> IA、IB期（根据OCR识别错误修复规则）
        # 说明：OCR识别时误将罗马数字I识别为竖线|，导致|A期、|B期等错误
        # 1. 标题中的情况（最具体，优先匹配）：# 5.1 |A、|B期 -> # 5.1 IA、IB期
        (r'#\s*(\d+\.\d+)\s*\|A、\|B期', r'# \1 IA、IB期', "修复标题中的竖线OCR错误：|A、|B期"),
        # 2. 连续的情况：|A、|B期 -> IA、IB期（处理标题和正文中的连续错误）
        (r'\|A、\|B期', r'IA、IB期', "修复竖线OCR错误：|A、|B期"),
        # 3. 单个的情况：|A期 -> IA期, |B期 -> IB期, |C期 -> IC期, |D期 -> ID期
        # 注意：使用负向后顾断言(?<!\|)和负向前瞻断言(?!\|)避免误匹配Markdown表格中的|
        (r'(?<!\|)\|([A-D])期(?!\|)', r'I\1期', "修复竖线OCR错误：|X期（X为A-D）"),
        # 修复标题中缺少罗马数字I的OCR错误：A、IB期 -> IA、IB期（根据OCR识别错误修复规则）
        # 说明：OCR识别时遗漏了罗马数字I，导致标题中缺少I
        # 注意：这里需要匹配全角罗马数字Ⅰ的情况
        (r'#\s+A、ⅠB期', r'# ⅠA、ⅠB期', "修复标题中缺少全角罗马数字Ⅰ的OCR错误：A、ⅠB期 -> ⅠA、ⅠB期"),
        (r'#\s+A、IB期', r'# IA、IB期', "修复标题中缺少罗马数字I的OCR错误：A、IB期 -> IA、IB期"),
        # 修复罗马数字和字母之间的多余空格：II A、II B -> IIA、IIB
        # 说明：OCR识别时在罗马数字（I、II、III）和字母（A、B、C等）之间添加了多余空格
        # 匹配模式：罗马数字 + 空格 + 字母（在标题或正文中）
        (r'(?<![A-Za-z])([IVX]+)\s+([A-D])(?![A-Za-z])', r'\1\2', "修复罗马数字和字母之间的多余空格：II A -> IIA"),
        # 修复全角罗马字符和字母之间的多余空格：Ⅲ A、Ⅲ B -> ⅢA、ⅢB
        # 说明：在章节标题中，全角罗马字符（Ⅲ、Ⅱ、Ⅰ等）和字母（A、B、C等）之间有多余空格
        (r'([ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ])\s+([A-D])', r'\1\2', "修复全角罗马字符和字母之间的多余空格：Ⅲ A -> ⅢA"),
        # 修复"可手术"和全角罗马字符之间的多余空格：可手术 Ⅲ -> 可手术Ⅲ
        (r'(可手术)\s+([ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ])', r'\1\2', "修复'可手术'和全角罗马字符之间的多余空格"),
        # 修复目录中"ⅢA 或 ⅢB"之间的多余空格：ⅢA 或 ⅢB -> ⅢA或ⅢB
        # 说明：目录部分（不以#开头）的章节名称中，全角罗马字符和"或"之间的空格需要移除
        (r'([ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ][A-D])\s+或\s+([ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ][A-D])', r'\1或\2', "修复目录中'ⅢA 或 ⅢB'之间的多余空格"),
        # 修复目录中章节名称和页码标记之间的多余空格
        # 说明：目录中章节名称和页码标记（·数字 或 数字）之间的空格需要统一
        # 匹配格式：章节名称 · 页码（如 "5.5 ... 治疗 · 98"）
        (r'([^\s])\s+·\s+(\d+)', r'\1·\2', "修复目录中章节名称和页码标记之间的多余空格（·格式）"),
        # 匹配格式：章节名称 页码（如 "5.5.2 ... 治疗 116"），只匹配以数字开头的行（目录格式）
        # 匹配模式：数字.数字... 章节名称 页码（行尾）
        (r'^(\d+[\.\d]*\s+.*[^\s])\s+(\d+)\s*$', r'\1·\2', "修复目录中章节名称和页码标记之间的多余空格（数字格式）"),
        # 修复章节标题中括号内TNM分期的空格：T3 N2 M0 -> T3N2M0
        # 说明：在章节标题的括号内，TNM分期（如T3 N2 M0）中的空格需要移除
        # 注意：此时括号已经是全角格式，所以只需要处理全角括号的情况
        (r'（([^）]*?T\d+)\s+(N\d+)\s+(M\d+[^）]*?)）', r'（\1\2\3）', "修复章节标题中全角括号内TNM分期的空格"),
        # 修复"产术"OCR错误（根据OCR识别错误修复规则）
        # 4.1 标题中的产术（优先匹配标题）
        (r'#\s*产术(ⅢA|ⅢB|III[AB]|期)', r'# 可手术\1', "修复标题中的产术OCR错误"),
        # 4.2 处理"或产术"的情况
        (r'或产术(ⅢA|ⅢB|III[AB]|期)', r'或可手术\1', "修复'或产术'OCR错误"),
        # 4.3 一般情况下的产术
        (r'产术(ⅢA|ⅢB|III[AB]|期)', r'可手术\1', "修复产术OCR错误"),
        # 修复数字范围中的多余空格
        (r'(\d)\s*~\s*(\d)', r'\1~\2', "修复数字范围中的多余空格"),
        # 修复章节标题格式
        (r'#\s+(\d)', r'# \1', "修复章节标题格式"),
        # 修复5.1和5.2章节标题中的罗马数字OCR错误：IA、IB期 -> ⅠA、ⅠB期 或 ⅡA、ⅡB期
        # 说明：OCR识别时将全角罗马数字Ⅰ、Ⅱ识别为半角字母I，需要修复
        (r'#\s*5\.1\s+IA、IB期', r'# 5.1 ⅠA、ⅠB期', "修复5.1章节标题中的罗马数字OCR错误：IA、IB期 -> ⅠA、ⅠB期"),
        (r'#\s*5\.2\s+IA、IB期', r'# 5.2 ⅡA、ⅡB期', "修复5.2章节标题中的罗马数字OCR错误：IA、IB期 -> ⅡA、ⅡB期"),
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
    
    # 生成修复规则报告（如果还没有）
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
    input_file = r'doc\2025_csco_nsclc_full_人工.md'
    output_dir = r'pro_data'
    rules_file = r'OCR识别错误修复规则.md'
    
    print("开始处理OCR识别错误修复...")
    
    # 检查输入文件是否存在
    if not os.path.exists(input_file):
        print(f"错误：输入文件不存在: {input_file}")
        return
    
    # 创建输出目录
    create_output_directory(output_dir)
    
    # 生成输出文件名（在原文件名后添加_convert后缀）
    input_filename = os.path.basename(input_file)
    # 分离文件名和扩展名
    name, ext = os.path.splitext(input_filename)
    # 添加_convert后缀
    output_filename = f"{name}_clean{ext}"
    output_path = os.path.join(output_dir, output_filename)
    
    # 处理文件
    print(f"处理文件: {input_file}")
    print(f"输出文件: {output_path}")
    
    # 读取文件内容
    print("正在读取文件...")
    content = read_document(input_file)
    print(f"文件大小: {len(content)} 字符")
    
    # 修复OCR错误
    print("\n开始修复OCR错误...")
    try:
        fixed_content, fix_stats = fix_ocr_errors(content)
        print("OCR错误修复完成！")
    except Exception as e:
        print(f"修复过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # 保存修复后的内容
    print(f"\n正在保存文件到: {output_path}")
    try:
        save_document(output_path, fixed_content)
        print("文件保存成功！")
    except Exception as e:
        print(f"保存文件失败: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # 输出统计信息
    print(f"\n修复统计:")
    for desc, count in fix_stats.items():
        print(f"  - {desc}: {count} 处")
    
    print(f"\nOCR识别错误修复完成！")
    print(f"修复后的文件保存在: {output_path}")


if __name__ == "__main__":
    main()