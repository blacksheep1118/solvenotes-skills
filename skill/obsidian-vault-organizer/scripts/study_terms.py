"""Recognize technical terms in Chinese study notes before checking for unfinished text."""

from __future__ import annotations

import re

FORMAT_FIELD_CONTEXT_RE = re.compile(r"`[^`\n]*\.format\b[^`\n]*`|格式字符串|字符串格式化")
FIELD_CLAUSE_RE = re.compile(r"[^，,|\n]+")
FIELD_SENTENCE_RE = re.compile(r"[^。！？!?；;\n]+")
PARAMETER_EXAMPLE_RE = re.compile(r"`(?:[.\w]+\([^`\n]*\)|\?|\$\d+|:\w+|%s)`")
COMMENT_FIELD_RE = re.compile(r"(注释(?:中|里)?(?:描述|说明|提到|标注)(?:了|的)?)占位符")
# Match the individual marker only in a redaction operation or a description
# of the replacement's coordinates. Keep other warnings in the same clause.
REDACTION_FIELD_RE = re.compile(
    r"((?:人名|姓名|手机号|敏感字段|敏感片段)(?:替换[为成]|换成)(?:一个|单个)?(?:脱敏)?)占位符"
    r"|(?<=脱敏)占位符(?=的?(?:长度|边界|偏移|跨度|映射))"
)
PARAMETER_TERM_RE = re.compile(
    r"(?:(?<=参数)|(?<=参数的)|(?<=形参)|(?<=实参))占位符"
    r"|占位符(?=[，,]\s*(?:要|需|应|须)?(?:换成|替换为|替换成)"
    r"(?:实际|具体)?(?:参数|实参|值|选项|路径|文件名|变量名))"
)
# Mask only the two flagged characters. A second editorial marker on the
# same line must remain visible, including one in the same table cell.
PADDING_SAMPLE_RE = re.compile(
    r"(?:(?<=屏蔽)|(?<=排除)|(?<=掩码过滤))占位(?=样本|输入)"
    r"|(?<=比较有无)占位(?=样本)"
    r"|占位(?=(?:输入|样本)(?:的有效掩码|(?:并|后|，再)屏蔽(?:其)?(?:损失|贡献|梯度)))"
    r"|占位(?=样本(?:（sentinel）|[(]sentinel[)]|对真实(?:样本|预测)))",
    re.IGNORECASE,
)
# A media token reserves a model input position. Do not exempt an
# illustration left unfinished, or other markers in the same table row.
MEDIA_TOKEN_RE = re.compile(
    r"(?<=图像|图片|视频|音频)占位(?=词元|符的词元|[ ]?token(?![a-z0-9_]))",
    re.IGNORECASE,
)
# In a stack trace a token can occupy a slot even if it has no value.
# Preserve offsets and avoid masking editorial uses such as “图先占位置”.
TOKEN_SLOT_RE = re.compile(
    r"((?:记号|词元|运算符|分隔符|括号|栈项|空格)(?:也|仍|都|各|同样)?)占位(?=置)"
)
# A list such as “前景占位置 2、4” assigns indexed positions. Require a
# subject and a complete list. Keep editorial cues and mask only the marker.
INDEXED_POSITIONS_RE = re.compile(
    r"(?<=[\u4e00-\u9fffA-Za-z0-9])(?<![先暂仅处图注示例表])占位"
    r"(?=置[ \t]?[0-9]+(?:、[0-9]+)+(?=[，。！？；,;| \t]|$))"
)


# Require both named arguments in the nearest inline command, in this
# sentence or the one immediately before it, within the same table cell.
CLI_CONTEXT_RE = re.compile(
    r"(?<!`)`(?P<command>[A-Za-z0-9_./-]+[ \t]+[^`|\n]+)`"
    r"[^`|。！？!?；;\n]*(?:。[^`|。！？!?；;\n]*)?\Z"
)
CLI_ARGUMENT_RE = re.compile(r"(?:^|[ \t=])<[A-Za-z_][\w.-]*>(?=[ \t]|$)")
CLI_FIELD = r"(?:[A-Za-z][\w-]*[ \t]*|[\u4e00-\u9fff]{1,8})(?:名|路径|编号|地址|端口|版本号|标识)"
CLI_PAIR_RE = re.compile(
    r"(?:把|将)(?:这)?(?:两个|两处)占位符(?:分别|依次)(?:换成|替换为|替换成)[ \t]*"
    rf"{CLI_FIELD}(?:和|与|、){CLI_FIELD}(?=[，,。！？；;| \t]|$)"
)
# Count a specific unit after excluding sentinel values. Leave incomplete
# counts and unrelated editorial markers visible.
SENTINEL_COUNT_RE = re.compile(
    r"(?:(?<=排除)|(?<=剔除)|(?<=过滤掉))占位"
    r"(?=值后[，,]?[ \t]*(?:还有|有|共有?|还?剩(?:下)?)[ \t]*"
    r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)[ \t]*(?:个|条|行|种)(?:不同的|独立的)?"
    r"(?:[\u4e00-\u9fff]{0,5}编号|记录|标签|样本|用户|玩家|数据行|键)(?=[，,。！？；;| \t]|$))"
)


def _mask_cli_pair(line: str, masked_line: str) -> str:
    def replace_pair(match: re.Match[str]) -> str:
        context = CLI_CONTEXT_RE.search(line, max(0, match.start() - 256), match.start())
        if context and len(CLI_ARGUMENT_RE.findall(context["command"])) == 2:
            return match.group().replace("占位", "  ", 1)
        return match.group()

    return CLI_PAIR_RE.sub(replace_pair, masked_line)


def mask_field_terms(line: str, masked_line: str) -> str:
    """Mask technical terms while preserving offsets for inline-code checks."""
    if "占位" not in masked_line:
        return masked_line
    if "占位置" in masked_line:
        masked_line = TOKEN_SLOT_RE.sub(r"\1  ", masked_line)
        masked_line = INDEXED_POSITIONS_RE.sub("  ", masked_line)
    masked_line = MEDIA_TOKEN_RE.sub("  ", masked_line)
    if "占位样本" in masked_line or "占位输入" in masked_line:
        masked_line = PADDING_SAMPLE_RE.sub("  ", masked_line)
    if "占位值" in masked_line:
        masked_line = SENTINEL_COUNT_RE.sub("  ", masked_line)
    if "占位符" not in masked_line:
        return masked_line
    if "`" in line:
        masked_line = _mask_cli_pair(line, masked_line)

    def mask_sentence(match: re.Match[str]) -> str:
        sentence = match.group()
        if "占位符" not in sentence:
            return sentence
        # Code masking preserves offsets, even for punctuation inside inline code.
        original = line[match.start():match.end()]
        # Keep a draft marker in another clause or table cell visible.
        if FORMAT_FIELD_CONTEXT_RE.search(original):
            def mask_format_field(clause: re.Match[str]) -> str:
                raw = original[clause.start():clause.end()]
                if FORMAT_FIELD_CONTEXT_RE.search(raw):
                    return clause.group().replace("占位符", "   ")
                return clause.group()

            sentence = FIELD_CLAUSE_RE.sub(mask_format_field, sentence)
        sentence = REDACTION_FIELD_RE.sub(r"\1   ", sentence)
        sentence = COMMENT_FIELD_RE.sub(r"\1   ", sentence)
        if PARAMETER_EXAMPLE_RE.search(original):
            return PARAMETER_TERM_RE.sub("   ", sentence)
        return sentence

    return FIELD_SENTENCE_RE.sub(mask_sentence, masked_line)
