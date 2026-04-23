from server.language import detect_output_language


def build_revised_excerpt(article: str) -> str:
    stripped = article.strip()
    if not stripped:
        return ""

    first_paragraph = stripped.split("\n\n")[0]
    sentences = [sentence.strip() for sentence in first_paragraph.split(".") if sentence.strip()]
    rewritten = []
    for sentence in sentences[:3]:
        words = sentence.split()
        if len(words) > 20:
            midpoint = len(words) // 2
            rewritten.append(" ".join(words[:midpoint]) + ".")
            rewritten.append(" ".join(words[midpoint:]) + ".")
        else:
            rewritten.append(sentence.rstrip(".") + ".")
    return " ".join(rewritten[:4])


def score_to_grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def heuristic_review(article: str, criteria: dict) -> dict:
    language = detect_output_language(article)
    paragraphs = [block.strip() for block in article.split("\n\n") if block.strip()]
    sentences = [
        sentence.strip()
        for sentence in article.replace("\n", " ").split(".")
        if sentence.strip()
    ]
    words = [word for word in article.replace("\n", " ").split() if word]
    avg_sentence = (sum(len(sentence.split()) for sentence in sentences) / len(sentences)) if sentences else 0

    scores = []
    findings = []
    revisions = []
    strengths = []

    for dimension in criteria["dimensions"]:
        score = 70
        rationale = "Baseline heuristic score." if language == "en" else "启发式基础分。"

        if dimension["id"] == "clarity":
            if avg_sentence <= 18:
                score = 84
                rationale = (
                    "Sentence length is fairly controlled, which helps readability."
                    if language == "en"
                    else "句长控制得较好，可读性更强。"
                )
            elif avg_sentence <= 26:
                score = 74
                rationale = (
                    "Readability is acceptable, but several sentences may be dense."
                    if language == "en"
                    else "整体可读性尚可，但部分句子偏密。"
                )
            else:
                score = 58
                rationale = (
                    "Long sentence length suggests the prose may be hard to parse."
                    if language == "en"
                    else "句子过长，读者理解成本可能偏高。"
                )
        elif dimension["id"] == "structure":
            if len(paragraphs) >= 4:
                score = 82
                rationale = (
                    "The draft has multiple paragraph units, which usually supports pacing."
                    if language == "en"
                    else "草稿已有多个段落单元，通常更有利于节奏推进。"
                )
            elif len(paragraphs) >= 2:
                score = 70
                rationale = (
                    "There is some structure, but the progression may still feel compressed."
                    if language == "en"
                    else "已有基本结构，但推进仍可能显得偏紧。"
                )
            else:
                score = 54
                rationale = (
                    "The article appears under-paragraphed, which weakens flow and scanability."
                    if language == "en"
                    else "段落划分不足，会削弱行文流畅度与扫读体验。"
                )
        elif dimension["id"] == "evidence":
            evidence_tokens = ("for example", "because", "data", "study", "research", "according to", "%")
            hits = sum(1 for token in evidence_tokens if token in article.lower())
            if hits >= 3:
                score = 80
                rationale = (
                    "The draft signals support or explanation in several places."
                    if language == "en"
                    else "草稿在多个位置提供了支撑或解释。"
                )
            elif hits >= 1:
                score = 66
                rationale = (
                    "Some support is present, but important claims may still need backing."
                    if language == "en"
                    else "已有部分支撑，但关键论述仍需要补强。"
                )
            else:
                score = 50
                rationale = (
                    "Claims do not show much visible support or sourcing."
                    if language == "en"
                    else "当前论述缺少明显的支撑、例证或来源。"
                )
        elif dimension["id"] == "engagement":
            if any(token in article.lower() for token in ("imagine", "consider", "why", "story", "example")):
                score = 78
                rationale = (
                    "The draft uses rhetorical or illustrative cues that can keep readers engaged."
                    if language == "en"
                    else "草稿使用了设问或举例等手法，较有助于维持读者兴趣。"
                )
            else:
                score = 62
                rationale = (
                    "The article is informative but may need stronger hooks or examples."
                    if language == "en"
                    else "信息有一定内容，但还需要更强的开头抓力或例子。"
                )
        elif dimension["id"] == "revision_priority":
            score = 100 - min(40, max(0, int(abs(18 - avg_sentence) * 1.5) + (0 if len(paragraphs) >= 3 else 18)))
            rationale = (
                "Estimated from readability and paragraph structure; lower scores indicate more urgent revision."
                if language == "en"
                else "根据可读性与段落结构估算；分数越低，说明该项越需要优先修改。"
            )

        score = max(0, min(100, int(score)))
        scores.append(
            {
                "id": dimension["id"],
                "label": dimension["label"],
                "weight": dimension["weight"],
                "score": score,
                "rationale": rationale,
            }
        )

    weighted_total = sum(item["score"] * item["weight"] for item in scores) / sum(item["weight"] for item in scores)
    rounded_total = int(round(weighted_total))

    if rounded_total >= 80:
        verdict = "Strong draft with targeted revision opportunities." if language == "en" else "这是一版较强的草稿，但仍有一些可定向优化的空间。"
    elif rounded_total >= 65:
        verdict = "Promising draft that needs revision in a few key areas." if language == "en" else "这版草稿有潜力，但仍需在几个关键点上进一步修改。"
    else:
        verdict = "Core article goals are visible, but the draft needs a heavier rewrite." if language == "en" else "核心意图已经可见，但当前草稿仍需要更大幅度的重写。"

    if avg_sentence > 24:
        revisions.append(
            {
                "priority": "high" if language == "en" else "high",
                "issue": "Sentence density" if language == "en" else "句子过密",
                "action": (
                    "Split long sentences and move one idea per sentence where possible."
                    if language == "en"
                    else "把长句拆开，尽量做到一句只承载一个主要意思。"
                ),
                "impact": (
                    "Improves readability and reduces reader fatigue."
                    if language == "en"
                    else "这样能提升可读性，并降低读者疲劳感。"
                ),
            }
        )
    if len(paragraphs) < 3:
        revisions.append(
            {
                "priority": "high" if language == "en" else "high",
                "issue": "Weak paragraph structure" if language == "en" else "段落结构偏弱",
                "action": (
                    "Break the article into an introduction, body sections, and a closing takeaway."
                    if language == "en"
                    else "建议拆分为开头、主体段落和结尾收束，以形成更清晰的结构。"
                ),
                "impact": (
                    "Makes the piece easier to scan and improves logical flow."
                    if language == "en"
                    else "这样更便于阅读扫视，也能增强逻辑推进。"
                ),
            }
        )
    if not any(token in article.lower() for token in ("for example", "according to", "research", "study")):
        revisions.append(
            {
                "priority": "medium" if language == "en" else "medium",
                "issue": "Thin support" if language == "en" else "支撑不足",
                "action": (
                    "Add one concrete example, source, or explanation for each major claim."
                    if language == "en"
                    else "为每个主要判断补上一条更具体的例子、来源或解释。"
                ),
                "impact": (
                    "Improves credibility and persuasiveness."
                    if language == "en"
                    else "这样可以提升可信度和说服力。"
                ),
            }
        )

    if avg_sentence <= 20:
        strengths.append("Sentence length is controlled enough to support readability." if language == "en" else "句长控制较稳，可读性基础不错。")
    if len(paragraphs) >= 3:
        strengths.append("The draft already has visible sectioning or pacing." if language == "en" else "草稿已经具备一定的分段和节奏感。")
    if len(words) >= 300:
        strengths.append("The article has enough substance to support a detailed revision pass." if language == "en" else "篇幅与内容量已经足以支撑一次更细致的修改。")
    if not strengths:
        strengths.append("The draft contains enough direction to begin a structured rewrite." if language == "en" else "草稿已经提供了足够方向，可以进入结构化修改。")

    findings.append(
        {
            "title": "Readability snapshot" if language == "en" else "可读性概览",
            "detail": (
                f"Average sentence length is about {avg_sentence:.1f} words across {len(sentences)} sentences."
                if language == "en"
                else f"当前共有约 {len(sentences)} 句，平均句长约为 {avg_sentence:.1f} 个词或字词单元。"
            ),
        }
    )
    findings.append(
        {
            "title": "Structure snapshot" if language == "en" else "结构概览",
            "detail": (
                f"The article is organized into {len(paragraphs)} paragraph block(s)."
                if language == "en"
                else f"当前文本大致分为 {len(paragraphs)} 个段落单元。"
            ),
        }
    )

    return {
        "mode": "heuristic",
        "summary": verdict,
        "overall_score": rounded_total,
        "grade": score_to_grade(rounded_total),
        "scores": scores,
        "strengths": strengths,
        "findings": findings,
        "revisions": revisions,
        "revised_excerpt": build_revised_excerpt(article),
    }
