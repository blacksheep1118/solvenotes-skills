import check_language_rigor
from check_language_rigor import (
    audit_line,
    classify_claim,
    deduplicate_issues,
    mask_inline_code,
    visible_wikilink_text,
)


def test_explicit_denials_of_a_guarantee_are_local() -> None:
    for text in (
        "改版后不再有按时送达的保证。",
        "新流程不因此获得进度保证。",
        "换用工具未由此得到成功的保证。",
        "系统不额外保证所有任务成功。",
    ):
        assert classify_claim("保证", text) == "NEGATED_GUARANTEE", text
        assert audit_line(text, 8, "demo.md") == [], text


def test_denial_leaves_an_adjacent_promise_visible() -> None:
    for denial in ("不保证及时送达", "没有进度保证", "不再有退款的保证", "不额外保证到达时间"):
        promise = "服务保证所有订单成功"
        for text in (
            f"{denial}，但{promise}。",
            f"{promise}，{denial}。",
            f"{denial}然而{promise}。",
            f"{denial}却{promise}。",
            f"{denial}也保证所有订单成功。",
            f"{promise}且{denial}。",
            f"{denial}；{promise}。",
            f"| {denial} | {promise} |",
        ):
            issue, = audit_line(text, 9, "demo.md")
            assert issue.high_confidence and issue.term == "保证", text
            assert issue.line == 9 and issue.sentence == text


def test_guarantee_scope_keeps_conditions_quotes_and_predicates_distinct() -> None:
    for text in (
        "如果开启重试，服务保证所有请求成功。",
        "如果资源充足，程序保证所有任务完成并保证所有记录保留。",
        "哪个步骤保证所有记录入库，哪个步骤保证可以恢复？",
        "不保证收到回执，是否就能保证所有订单成功？",
        "不保证通过，也未保证发放结果。",
        "如果开启重试，服务保证按时送达，但不保证免运费。",
        "原句是“提供者保证所有订单成功，但不保证时限”。",
        '原句是"提供者不保证时限，但保证所有订单成功"。',
        "原句是'提供者不保证时限，但保证所有订单成功'。",
        "`不保证退款，服务保证所有订单成功`",
    ):
        assert audit_line(text, 10, "demo.md") == [], text
    for text in (
        "不再有排队环节，服务保证所有请求成功。",
        "服务不再有排队环节并保证所有请求成功。",
        "工具获得成功的保证。",
        "服务额外保证所有订单成功。",
        "工具不保证时限，却保证所有任务成功。",
        "原句是“工具不保证时限”，服务保证所有订单成功。",
        '原句是"工具不保证时限"，服务保证所有订单成功。',
    ):
        issue, = audit_line(text, 11, "demo.md")
        assert issue.term == "保证", text
        if "所有" in text:
            assert issue.high_confidence, text


def test_probability_one_needs_a_mathematical_review() -> None:
    for text in (
        "两次独立连续抽样在实数模型下几乎必然得到相异结果。",
        "来自连续分布的独立样本几乎必然互不相等。",
        "这列随机变量几乎必然趋于零。",
        "样本均值几乎必然收敛到零。",  # Not true without additional assumptions.
    ):
        issue, = audit_line(text, 7, "demo.md")
        assert issue.category == "MANUAL_REVIEW" and not issue.high_confidence, text
        assert "概率" in issue.suggestion and issue.sentence == text


def test_probability_one_does_not_excuse_an_unrelated_claim() -> None:
    for text in (
        "服务几乎必然成功。",
        "连续分布已讲完，服务几乎必然成功。",
        "采样完成后处理几乎必然成功。",
        "两次独立连续抽样必然取到不同的数。",
        "系统对随机变量做了记录，几乎必然修复故障。",
        "独立连续抽样后服务几乎必然成功。",
        "| 连续分布 | 服务几乎必然成功 |",
    ):
        issue, = audit_line(text, 8, "demo.md")
        assert issue.high_confidence, text
    for suffix in ("，产品必然成功", "但产品几乎必然成功", "且必然成功", " | 传输必然成功 |", "且产品必然成功"):
        text = "样本均值几乎必然收敛" + suffix + "。"
        first, second = audit_line(text, 8, "demo.md")
        assert not first.high_confidence and second.high_confidence, text
        assert deduplicate_issues([second, first]) == [second]
    for join in (" 且 ", "，", " | "):
        text = "服务必然成功" + join + "样本均值几乎必然收敛。"
        first, second = audit_line(text, 8, "demo.md")
        assert first.high_confidence and not second.high_confidence, text
        assert deduplicate_issues([second, first]) == [first]


def test_probability_one_preserves_code_questions_and_quotations() -> None:
    for text in (
        "`随机变量几乎必然相同`",
        "样本均值几乎必然收敛吗？",
        "请判断“随机变量几乎必然相等”。",
    ):
        assert not audit_line(text, 9, "demo.md"), text


def test_explicit_premise_needs_a_proof_check() -> None:
    for text in (
        "先定范围。若整数为偶数，且大于二，则它必然是合数。",
        "如果整数大于二, 则它必然是合数。",  # False, even though conditional.
    ):
        issue, = audit_line(text, 8, "demo.md")
        assert issue.category == "MANUAL_REVIEW" and not issue.high_confidence
        assert "前提" in issue.suggestion


def test_first_premise_does_not_hide_a_new_assertion() -> None:
    for ending in ("，但服务必然成功", "，服务必然成功", "然而服务必然成功", "且服务必然成功"):
        text = "若整数为偶数，且大于二，则它必然是合数" + ending + "。"
        first, second = audit_line(text, 4, "demo.md")
        assert not first.high_confidence and second.high_confidence
        assert deduplicate_issues([first, second]) == [second]
        assert deduplicate_issues([second, first]) == [second]


def test_unpaired_clauses_stay_strict() -> None:
    for text in (
        "若干样本通过，则服务必然成功。",
        "若尚未结束，则继续处理，服务必然成功。",
        "若尚未结束，则先重试。服务必然成功。",
        "若尚未结束，则先重试；服务必然成功。",
        "若尚未结束，但服务必然成功。",
        "若， 则服务必然成功。",
        "则服务必然成功。",
    ):
        issue, = audit_line(text, 5, "demo.md")
        assert issue.high_confidence, text


def test_unqualified_absolute_claim_is_reported() -> None:
    issues = audit_line("BatchNorm解决梯度消失。", 1, "demo.md")
    assert [issue.term for issue in issues] == ["解决"]
    assert "缓解" in issues[0].suggestion
    assert issues[0].category == "ENGINEERING_PROMISE"


def test_negated_and_conditional_claims_are_allowed() -> None:
    assert audit_line("BatchNorm不能完全解决梯度消失，在该设置下通常有助于稳定训练。", 2, "demo.md") == []


def test_first_claim_requires_citation_but_evidence_claim_can_be_kept() -> None:
    assert audit_line("该方法首次提出统一框架。", 3, "demo.md")
    assert audit_line("论文首次提出统一框架，并在实验中显著提升 PSNR。", 4, "demo.md") == []


def test_technical_complete_term_is_not_a_performance_claim() -> None:
    assert audit_line("完全二叉树的高度为 h。", 5, "demo.md") == []


def test_commonmark_code_span_with_shorter_inner_ticks_is_masked() -> None:
    line = "`` code ` [[x]] 解决保证 ``"
    assert mask_inline_code(line).strip() == ""
    assert audit_line(line, 6, "demo.md") == []


def test_longer_backtick_run_does_not_close_a_shorter_code_span() -> None:
    line = "`` code ``` 解决保证 ``"
    assert mask_inline_code(line).strip() == ""


def test_unconditional_universal_guarantee_is_high_confidence() -> None:
    issues = audit_line("该系统保证所有请求成功。", 7, "demo.md")
    assert [issue.term for issue in issues] == ["保证"]
    assert issues[0].high_confidence is True
    assert issues[0].category == "ENGINEERING_PROMISE"


def test_nonjudgment_of_inevitability_is_not_an_inevitability_claim() -> None:
    sentence = (
        "表格未标注资源开放性，正文未点名基线或区分百分比/百分点，"
        "故不判定两种口径已调和或必然矛盾。"
    )
    assert audit_line(sentence, 1, "demo.md") == []

    issues = audit_line("两种口径必然矛盾。", 2, "demo.md")
    assert [issue.term for issue in issues] == ["必然"]
    assert issues[0].high_confidence is True

    contrast = audit_line("无法判定前项，但模型必然成功。", 3, "demo.md")
    assert [issue.term for issue in contrast] == ["必然"]
    assert contrast[0].high_confidence is True

    two_claims = audit_line("无法判定模型必然成功，但另一模型必然失败。", 4, "demo.md")
    assert [issue.term for issue in two_claims] == ["必然"]
    assert two_claims[0].high_confidence is True


def test_denied_claim_scope_covers_voice_lists_and_quoted_examples() -> None:
    assert audit_line("不声称这种表达必然加分。", 5, "demo.md") == []
    assert audit_line(
        "它不保证交易必然连续、价格必然合理或投资者不发生亏损。",
        6,
        "demo.md",
    ) == []
    assert audit_line(
        "过程度量不能被误解为“只要流程正确，质量就必然好”。",
        7,
        "demo.md",
    ) == []

    positive_after_contrast = audit_line(
        "它不保证交易必然连续、价格必然合理或投资者不发生亏损，"
        "但该模型必然成功。",
        8,
        "demo.md",
    )
    assert [issue.term for issue in positive_after_contrast] == ["必然"]
    assert positive_after_contrast[0].high_confidence is True

    quoted_then_positive = audit_line(
        "过程度量不能被误解为“只要流程正确，质量就必然好”，"
        "但该模型必然成功。",
        9,
        "demo.md",
    )
    assert [issue.term for issue in quoted_then_positive] == ["必然"]
    assert quoted_then_positive[0].high_confidence is True


def test_claim_categories_keep_formal_and_negated_context_distinct() -> None:
    assert classify_claim("保证", "该算法保证所有请求成功。") == "ENGINEERING_PROMISE"
    assert classify_claim("保证", "该措施并不自动保证安全。") == "NEGATED_GUARANTEE"
    assert classify_claim("保证", "该策略通常保证较稳定的训练过程。") == "MANUAL_REVIEW"
    assert classify_claim("保证", "在给定条件下保证最短路正确。") == "CONDITIONAL_GUARANTEE"
    assert classify_claim("必然", "定理证明该结论必然成立。") == "FORMAL_GUARANTEE"
    assert classify_claim("首次提出", "该论文首次提出统一框架。") == "EMPIRICAL_OVERCLAIM"


def test_hedges_are_not_mistaken_for_negation() -> None:
    review = audit_line("该策略通常保证较稳定的训练过程。", 20, "demo.md")
    assert len(review) == 1
    assert review[0].category == "MANUAL_REVIEW"
    assert review[0].high_confidence is False

    universal = audit_line("该方法通常保证所有训练都稳定。", 21, "demo.md")
    assert len(universal) == 1
    assert universal[0].category == "ENGINEERING_PROMISE"
    assert universal[0].high_confidence is True


def test_claim_categories_cover_math_and_reporting_boundaries() -> None:
    assert classify_claim("保证", "满足下界条件时可找到存在的最小解图。") == "CONDITIONAL_GUARANTEE"
    assert classify_claim("保证", "DP 是对相邻数据集输出分布的量化保证。") == "FORMAL_GUARANTEE"
    assert classify_claim("保证", "实施则明确“未提供 DP 保证”。") == "QUESTION_OR_QUOTE"
    assert classify_claim("显著提升", "结果显示该方法显著提升性能。") == "EMPIRICAL_OVERCLAIM"
    assert classify_claim("保证", "该工程保证所有请求成功。") == "ENGINEERING_PROMISE"


def test_table_schema_labels_are_not_engineering_claims() -> None:
    header = "| 类型/算法 | 面试中常用的保证 | 容易说错的边界 |"
    assert classify_claim("保证", header) == "LABEL_OR_SCHEMA"
    assert audit_line(header, 18, "demo.md") == []
    assert audit_line("11. **通用 MIP 解决所有图问题**：专门算法可能快得多。", 19, "demo.md") == []

    claim_after_label = audit_line(
        "- **工程提示**：该系统保证所有请求成功。", 20, "demo.md"
    )
    assert len(claim_after_label) == 1
    assert claim_after_label[0].category == "ENGINEERING_PROMISE"
    assert claim_after_label[0].high_confidence is True


def test_scoped_guarantees_and_rejected_forcing_are_not_overclaims() -> None:
    assert audit_line("原子替换通常只在同一文件系统内有保证。", 20, "demo.md") == []
    assert audit_line("实际要求依 DBMS 而定，由唯一索引保证唯一。", 21, "demo.md") == []
    assert audit_line("组合通常优于强迫一种算法解决全部层次。", 22, "demo.md") == []


def test_definition_and_financial_compound_are_not_absolute_claims() -> None:
    assert audit_line("在数学定义中，数学上必然有 x=x。", 8, "demo.md") == []
    assert audit_line("保证金比例是保证金与融资交易金额之比。", 9, "demo.md") == []
    assert audit_line("质量保证属于项目管理职能。", 10, "demo.md") == []
    assert audit_line("该协议保证消息按序交付。", 11, "demo.md") == []
    assert audit_line("该措施并不自动保证安全。", 12, "demo.md") == []
    assert audit_line("这个方法是否能解决分布漂移？", 13, "demo.md") == []
    assert audit_line("满足下界条件时可找到存在的最小解图。", 14, "demo.md") == []
    assert audit_line("实施则明确“未提供 DP 保证”。", 15, "demo.md") == []


def test_wikilink_alias_audits_only_visible_label() -> None:
    assert visible_wikilink_text("[[隐藏/保证所有请求成功|可见标签]]").strip() == "可见标签"
    assert audit_line("[[隐藏/保证所有请求成功|可见标签]]", 10, "demo.md") == []

    assert audit_line("[[软件工程/普通目标|质量保证]]", 14, "demo.md") == []


def test_bare_wikilink_uses_visible_basename_once() -> None:
    assert audit_line("[[软件工程/质量保证]]", 15, "demo.md") == []


def test_bare_wikilink_keeps_visible_basename_and_heading() -> None:
    line = "[[普通目标#保证所有请求成功]]"
    assert visible_wikilink_text(line).strip() == "普通目标#保证所有请求成功"

    issues = audit_line(line, 16, "demo.md")
    assert [issue.term for issue in issues] == ["保证"]
    assert "普通目标#保证所有请求成功" in issues[0].sentence


def test_embedded_wikilink_is_not_visible_prose() -> None:
    line = "![[普通目标#保证所有请求成功]]"
    assert visible_wikilink_text(line).strip() == ""
    assert audit_line(line, 14, "demo.md") == []


def test_output_deduplicates_same_term_and_sentence() -> None:
    issues = audit_line("该流程保证可复现，也保证可比较。", 17, "demo.md")
    assert len(issues) == 2
    assert len(deduplicate_issues(issues)) == 1


def test_scan_ignores_tilde_and_long_backtick_fences(monkeypatch, tmp_path) -> None:
    note = tmp_path / "demo.md"
    note.write_text(
        "~~~text\n该系统保证所有请求成功。\n~~~\n"
        "````text\n```\n该系统保证所有请求成功。\n````\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(check_language_rigor, "markdown_files", lambda: [note])
    monkeypatch.setattr(check_language_rigor, "rel", lambda path: path.name)
    monkeypatch.setattr(check_language_rigor, "read_text", lambda path: path.read_text(encoding="utf-8"))
    monkeypatch.setattr(check_language_rigor, "infer_note_type", lambda path: "course_note")

    assert check_language_rigor.scan_notes() == []


def test_assurance_names_and_list_items_are_local_nouns() -> None:
    for text in (
        "图例列出了评估保证级 EAL。",
        "评价保证等级见附表。",
        "标题依次为人员、保证、组织。",
        "担保方式包括质押、保证等。",
        "担保方式有抵押和保证等。",
        "权限、保证、证据分开说明。",
        "相关选项有质押或保证。",
        "[[名词表|评估保证级]]见下图。",
    ):
        assert audit_line(text, 7, "example.md") == [], text


def test_nouns_do_not_hide_a_second_claim_in_either_order() -> None:
    for label in ("评估保证级", "质量保证", "质押、保证等", "服务、保证、组织"):
        for text in (f"类别有{label}，工具保证所有任务成功。", f"工具保证所有任务成功，另有{label}。"):
            issues = audit_line(text, 21, "example.md")
            assert len(issues) == 1, text
            assert issues[0].term == "保证" and issues[0].high_confidence, text
            assert issues[0].line == 21 and issues[0].sentence == text, text


def test_similar_words_still_expose_predicates() -> None:
    for text in (
        "评估保证所有任务成功。",
        "实验验证、保证所有请求成功。",
        "支持抵押和保证所有申请通过。",
        "软件保证等级永远不变。",
        "负责分流、保证等待时间为零。",
    ):
        issues = audit_line(text, 1, "example.md")
        assert len(issues) == 1 and issues[0].term == "保证", text
        if "所有" in text:
            assert issues[0].high_confidence


def test_negated_relation_is_local_to_one_occurrence() -> None:
    for wording in ("无必然联系", "无必然的关系", "无必然因果关系"):
        denial = "两项指标之间" + wording
        assert audit_line(denial + "。", 7, "example.md") == []
        for line in (
            f"{denial}，操作必然成功。",
            f"操作必然成功，但{denial}。",
            f"| {denial} | 操作必然成功 |",
        ):
            issue, = audit_line(line, 7, "example.md")
            assert issue.term == "必然" and issue.high_confidence, line
            assert issue.sentence == line


def test_financial_nouns_leave_actual_promises_visible() -> None:
    for label in ("查阅担保证券清单", "列出抵押、第三方保证等方式", "可用质押或第三方保证"):
        assert audit_line(label + "。", 9, "example.md") == [], label
        for line in (
            f"{label}，服务保证所有任务成功。",
            f"服务保证所有任务成功，{label}。",
        ):
            issue, = audit_line(line, 9, "example.md")
            assert issue.term == "保证" and issue.high_confidence, line
            assert issue.sentence == line


def test_nearby_affirmations_are_still_checked() -> None:
    for line in (
        "两件事有必然联系。",
        "两件事存在必然因果关系。",
        "这批记录的有无必然影响计费。",
        "这份声明的有无必然关系到成败。",
        "这项配置的有无必然联系到其他功能。",
        "第三方保证所有订单送达。",
        "使用抵押或第三方保证所有请求成功。",
        "核对清单、第三方保证所有订单送达。",
        "程序保证证券信息正确。",
    ):
        issue, = audit_line(line, 10, "example.md")
        assert issue.term in {"保证", "必然"}, line
        if "所有" in line or "必然" in line:
            assert issue.high_confidence, line


def test_guarantor_capacity_is_not_a_promise() -> None:
    for term in ("保证人偿付能力", "保证人的代偿能力", "保证人的偿债能力"):
        assert audit_line("请核对" + term + "。", 3, "note.md") == []
        for line in (
            f"{term}有限，服务保证所有订单送达。",
            f"服务保证所有订单送达，已核对{term}。",
            f"| {term} | 服务保证所有订单送达 |",
        ):
            issue, = audit_line(line, 3, "note.md")
            assert issue.term == "保证" and issue.high_confidence, line
    for line in ("系统保证人员到位。", "服务保证人工响应。", "系统保证人身安全。"):
        issue, = audit_line(line, 3, "note.md")
        assert issue.term == "保证", line


def test_finite_set_and_limited_ability_have_different_scopes() -> None:
    assert audit_line("状态空间有限，严格递减保证过程终止。", 1, "doc.md") == []
    issue, = audit_line("处理能力有限，系统保证所有请求成功。", 2, "doc.md")
    assert issue.high_confidence


def test_dimension_division_is_a_contextual_review_only():
    for sentence in (
        "若高宽都能整除 $p$，就能平铺。",
        "图像宽度可整除 16 时不必补边。",
        "输入通道数必须整除分组数。",
        "若 $H$ 和 $W$ 都能整除 $P$，有多少块？",
    ):
        issue, = audit_line(sentence, 4, "lesson.md")
        assert issue.line == 4 and issue.sentence == sentence
        assert issue.term == "整除" and issue.category == "DIVISIBILITY_DIRECTION"
        assert not issue.high_confidence and issue.confidence == "review"
        assert "余数" in issue.suggestion

    for sentence in (
        "高宽都能被 $p$ 整除。",
        "分组数应整除输入通道数。",
        "$p$ 能整除高宽。",
        "输入通道数不能整除时，先核对分组。",
        "若高宽都能整除且不填充，需要几块？",
        "用 `图像宽度可整除 16` 检索。",
        "[[高宽都能整除 16|分块]]",
    ):
        assert not audit_line(sentence, 4, "lesson.md"), sentence

    issues = audit_line("高宽都能整除 8。系统保证所有请求成功。", 7, "lesson.md")
    assert [(i.term, i.high_confidence) for i in issues] == [("整除", False), ("保证", True)]


def test_a_concessive_premise_does_not_hide_the_conclusion():
    for start in ("即使", "哪怕", "就算"):
        premise = start + "分组完全正确，"
        assert audit_line(premise + "各组比例仍可能不同。", 6, "example.md") == []
        for text in (
            premise + "系统也保证所有请求成功。",
            premise + "输出完全正确。",
            "系统完全正确，" + premise + "也需要核对结果。",
            start + "发生错误，系统也完全正确。",
            start + "发生错误系统也完全正确，照常运行。",
        ):
            issue, = audit_line(text, 6, "example.md")
            assert issue.high_confidence and issue.sentence == text
