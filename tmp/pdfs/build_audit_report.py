from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)


ROOT = Path(r"C:\Users\milan\OneDrive\Documents\Desktop\Prism\tts")
OUTPUT = ROOT / "output" / "pdf" / "indic_tts_system_audit.pdf"

NAVY = colors.HexColor("#102A43")
BLUE = colors.HexColor("#1F5B99")
TEAL = colors.HexColor("#007C83")
LIGHT_BLUE = colors.HexColor("#EAF2FB")
LIGHT_TEAL = colors.HexColor("#E6F5F4")
LIGHT_GOLD = colors.HexColor("#FFF6DD")
LIGHT_RED = colors.HexColor("#FCE8E6")
GRAY = colors.HexColor("#52606D")
LINE = colors.HexColor("#BCCCDC")


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold",
    fontSize=25, leading=30, textColor=NAVY, alignment=TA_CENTER, spaceAfter=8,
))
styles.add(ParagraphStyle(
    name="Subtitle", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=11, leading=16, textColor=GRAY, alignment=TA_CENTER, spaceAfter=18,
))
styles.add(ParagraphStyle(
    name="H1Audit", parent=styles["Heading1"], fontName="Helvetica-Bold",
    fontSize=17, leading=22, textColor=NAVY, spaceBefore=8, spaceAfter=8,
))
styles.add(ParagraphStyle(
    name="H2Audit", parent=styles["Heading2"], fontName="Helvetica-Bold",
    fontSize=12, leading=16, textColor=BLUE, spaceBefore=10, spaceAfter=5,
))
styles.add(ParagraphStyle(
    name="BodyAudit", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=9.3, leading=13.2, textColor=colors.HexColor("#243B53"), spaceAfter=6,
))
styles.add(ParagraphStyle(
    name="Small", parent=styles["BodyText"], fontName="Helvetica",
    fontSize=7.8, leading=10.4, textColor=GRAY,
))
styles.add(ParagraphStyle(
    name="AuditCode", parent=styles["BodyText"], fontName="Courier",
    fontSize=7.8, leading=10.2, textColor=colors.HexColor("#102A43"),
))
styles.add(ParagraphStyle(
    name="Callout", parent=styles["BodyText"], fontName="Helvetica-Bold",
    fontSize=10.2, leading=14, textColor=NAVY, spaceAfter=2,
))


def p(text, style="BodyAudit"):
    return Paragraph(text, styles[style])


def bullets(items):
    return [p(f"• {item}") for item in items]


def section(title, body=None):
    flow = [p(title, "H1Audit")]
    if body:
        flow.append(p(body))
    return flow


def callout(title, text, color=LIGHT_BLUE):
    table = Table([[p(title, "Callout")], [p(text)]], colWidths=[170 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), color),
        ("BOX", (0, 0), (-1, -1), 0.6, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


def grid(headers, rows, widths):
    data = [[p(h, "Small") for h in headers]]
    for row in rows:
        data.append([p(cell, "Small") for cell in row])
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.35, LINE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7FAFC")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(20 * mm, 13 * mm, 190 * mm, 13 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawString(20 * mm, 8 * mm, "Indic Multilingual Text Normalization Framework - System Audit")
    canvas.drawRightString(190 * mm, 8 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    doc = SimpleDocTemplate(
        str(OUTPUT), pagesize=A4, rightMargin=20 * mm, leftMargin=20 * mm,
        topMargin=18 * mm, bottomMargin=19 * mm, title="Indic TTS System Audit",
        author="Prism TTS project team",
    )
    story = []

    story += [Spacer(1, 23 * mm), p("Indic Text Normalization System", "ReportTitle"),
              p("Comprehensive implementation audit and study guide", "Subtitle")]
    story.append(callout(
        "Purpose of this report",
        "This is an evidence-based study guide for the repository at the time of review. It explains the implemented pipeline, walks through a representative input, distinguishes intended design from active code, and identifies what must be demonstrated for a research contribution.",
        LIGHT_TEAL,
    ))
    story += [Spacer(1, 8 * mm), p("Scope reviewed", "H2Audit")]
    story += bullets([
        "Repository architecture, Python modules, YAML language assets, tests, data pipeline, and FastAPI demonstration service.",
        "22 scheduled-language configuration files, grouped in Indo-Aryan, Dravidian, Tibeto-Burman, and Austroasiatic family files.",
        "Current dataset inventory and its generated statistics report.",
        "Current public research landscape for FST/WFST text normalization.",
    ])
    story += [Spacer(1, 10 * mm), p("Executive conclusion", "H2Audit")]
    story.append(callout(
        "The key finding",
        "The project is a good prototype for deterministic Indic normalization. However, the active compiler is presently a language-specific cardinal lookup FST. Universal and family configurations are not composed into it, the LLM induction module is not in the runtime path, and the available dataset is Hindi-only and does not evaluate the core number/date/currency claims. Treat the inheritance and verified induction system as the next research method to implement and evaluate - not as a completed result.",
        LIGHT_GOLD,
    ))
    story.append(PageBreak())

    story += section("1. The problem the system addresses", "Text normalization converts written tokens into the form a speech system should say. It must decide both <i>what a token means</i> and <i>how to verbalize it</i>. For example, 5 may be a cardinal, part of a date, a telephone digit, an ordinal, a currency amount, or a measurement.")
    story += [p("Why FSTs are used", "H2Audit")]
    story += bullets([
        "They are deterministic and inspectable: a rule can be read, tested, and corrected directly.",
        "They are fast at runtime after compilation and can be minimized and arc-sorted.",
        "They are appropriate where an incorrect spoken value is costly, such as money, dates, or identifiers.",
        "They are not automatically novel: Google-derived tooling, NVIDIA NeMo, and Indic-punct already use FST or WFST methods.",
    ])
    story += [p("Two separate decisions", "H2Audit")]
    story.append(grid(
        ["Decision", "Question", "Current repository component"],
        [
            ["Classification", "What semantic class is this text?", "Tokenizer + ContextAnalysisTransducer + SemanticContextClassifier"],
            ["Verbalization", "How should that class be spoken in a target language?", "GrammarCompiler plus server-side entity verbalization helpers"],
        ], [35 * mm, 65 * mm, 70 * mm]))
    story += [p("Terminology", "H2Audit"), p("The code uses an SIR, or Semantic Intermediate Representation. It serializes a classified token into a typed object such as CARDINAL, DATE, CURRENCY, TIME, ORDINAL, or TELEPHONE with attributes required for verbalization.")]
    story.append(PageBreak())

    story += section("2. Repository map", "The codebase separates configuration, runtime modules, tests, and data preparation. The following is the active architecture, not merely the desired one.")
    story.append(grid(
        ["Location", "Responsibility", "Implementation status"],
        [
            ["config/languages/", "Per-language lexical assets: cardinal numbers, ordinals, currency, months, time words, units, and some morphosyntactic triggers.", "22 YAML files exist."],
            ["config/families/", "Family metadata: number-system type and selected linguistic properties.", "Declared; not actively composed into the compiled FST."],
            ["config/universal_base.yaml", "Universal punctuation and number-group metadata.", "Declared; not actively loaded by the compiler."],
            ["src/tokenizer/", "NFC normalization and regex tokenization across common Indic scripts, URLs, numeric strings, hyphenated terms, and punctuation.", "Active."],
            ["src/classifier/", "Context features, semantic classes, and JSON-schema validation of the SIR.", "Active, rule based."],
            ["src/compiler/", "Pynini graph compilation, determinization, minimization, arc sorting, and FAR serialization.", "Active for direct cardinal mappings."],
            ["src/induction/", "LLM prompt client and FST graph checks.", "Present but not called by /api/normalize."],
            ["src/web/", "FastAPI endpoints and an explanatory UI.", "Active orchestration layer."],
            ["dataset_pipeline/", "Download, preprocess, validate, split, and summarize datasets.", "Active ingestion infrastructure."],
            ["tests/", "Unit, integration, and property-based tests.", "Tests target tokenizer, classifier, cardinal FST behavior, and graph checks."],
        ], [35 * mm, 84 * mm, 51 * mm]))
    story += [Spacer(1, 6 * mm), callout("Important reading note", "Several configuration values are currently catalogued as language knowledge but are not yet executable grammar rules. A configuration file is not evidence that the value affects normalization unless the active code reads and applies it.", LIGHT_GOLD)]
    story.append(PageBreak())

    story += section("3. Active runtime workflow", "For the normal web endpoint, the implementation follows the sequence below.")
    steps = [
        ("1", "Receive request", "POST /api/normalize receives text and a language code."),
        ("2", "Tokenize", "MultiScriptTokenizer normalizes input to NFC, skips whitespace, then applies ordered regex patterns."),
        ("3", "Add context", "ContextAnalysisTransducer attaches a window of up to three tokens to the left and right and derives currency, postposition, unit, and punctuation features."),
        ("4", "Classify", "SemanticContextClassifier identifies structured non-standard words such as date, time, ordinal, currency, telephone, or cardinal."),
        ("5", "Build SIR", "SIRTransformer can validate each entity against a JSON schema. The web endpoint directly uses classifier entities for its trace."),
        ("6", "Compile cardinal FST", "GrammarCompiler creates a Pynini string map from the selected language's cardinal table, then determinizes, minimizes, and arc-sorts it."),
        ("7", "Verbalize", "The server applies class-specific Python helpers. It composes cardinal inputs with the FST and uses a Python number-decomposition fallback if no direct mapping path exists."),
        ("8", "Return trace", "The API returns normalized text and a token/entity trace for the UI."),
    ]
    story.append(grid(["Step", "Stage", "What happens"], steps, [12 * mm, 42 * mm, 116 * mm]))
    story += [Spacer(1, 6 * mm), p("What is and is not an FST in this flow", "H2Audit")]
    story.append(grid(
        ["Claim", "Accurate reading of current code"],
        [
            ["Compiled FST", "Yes, but it maps the cardinal keys present in the selected language YAML to their words. It is not a full multi-class grammar."],
            ["Universal/family inheritance", "The compiler reads a family file but does not use its values in graph construction; universal_base is not loaded there."],
            ["Dataset verification", "Graph checks and unit tests exist, but the data pipeline is not connected to an automated evaluation of the normalizer."],
            ["Neural-symbolic induction", "An Ollama-based candidate-code generator exists, but it is separate from the normal API path and lacks a measured induction experiment."],
        ], [47 * mm, 123 * mm]))
    story.append(PageBreak())

    story += section("4. Worked example: end-to-end trace", "This example is chosen to exercise the major implemented semantic classes. The Devanagari suffix is shown in romanization below because the PDF's base font is intentionally kept portable for all readers.")
    story.append(callout("Example input", "INR 500, 29-06-2026, 3:15 baje, 9876543210, 5-van", LIGHT_TEAL))
    story += [Spacer(1, 5 * mm), p("Interpretation", "H2Audit"), p("The final item represents a Hindi-style ordinal construction: the numeric token 5 followed by an ordinal suffix. The actual tokenizer supports Indic script tokens, while this report uses a romanized suffix for cross-device legibility.")]
    story += [p("Step A: tokenization", "H2Audit")]
    story.append(grid(
        ["Span", "Token type", "Reason"],
        [
            ["INR", "LATIN", "Recognized as a configured currency indicator in left context."],
            ["500", "NUMERIC", "Numeric regex accepts ASCII and selected Indic digits."],
            ["29 - 06 - 2026", "NUMERIC / PUNCTUATION / NUMERIC / PUNCTUATION / NUMERIC", "Hyphens separate the date components."],
            ["3 : 15", "NUMERIC / PUNCTUATION / NUMERIC", "Colon separates a time expression."],
            ["9876543210", "NUMERIC", "Ten digits are later classified as TELEPHONE."],
            ["5 + ordinal suffix", "NUMERIC + script token", "Classifier detects a recognized following ordinal suffix."],
        ], [47 * mm, 47 * mm, 76 * mm]))
    story += [p("Step B: local context features", "H2Audit")]
    story.append(grid(
        ["Candidate", "Relevant feature", "Effect"],
        [
            ["500", "has_left_currency_symbol = true", "Classified as CURRENCY, normally with INR from the symbol map."],
            ["29-06-2026", "Five-token date pattern", "Classified as DATE with day=29, month=6, year=2026."],
            ["3:15", "Three-token time pattern", "Classified as TIME with hours=3, minutes=15."],
            ["9876543210", "10 cleaned numeric digits", "Classified as TELEPHONE."],
            ["5 + suffix", "Next token matches ordinal suffix", "Classified as ORDINAL."],
        ], [45 * mm, 62 * mm, 63 * mm]))
    story.append(PageBreak())

    story += section("5. Worked example: SIR and verbalization", "After semantic classification, each non-standard expression is represented by a class plus structured attributes. This protects the verbalizer from guessing the meaning of a raw string.")
    story += [p("Step C: illustrative SIR objects", "H2Audit")]
    sir_text = """CURRENCY:  {integer_part: \"500\", currency_unit: \"INR\"}\nDATE:      {day: \"29\", month: \"6\", year: \"2026\"}\nTIME:      {hours: \"3\", minutes: \"15\"}\nTELEPHONE: {integer_part: \"9876543210\"}\nORDINAL:   {integer_part: \"5\"}"""
    code_table = Table([[p(sir_text.replace("\n", "<br/>"), "AuditCode")]], colWidths=[170 * mm])
    code_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F0F4F8")),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(code_table)
    story += [Spacer(1, 5 * mm), p("Step D: language-specific output", "H2Audit")]
    story.append(grid(
        ["Entity", "Compiler / helper behavior", "Illustrative Hindi result in transliteration"],
        [
            ["CURRENCY", "FST verbalizes 500 if covered; otherwise Python decomposition. Currency word comes from Hindi config.", "paanch sau rupaye"],
            ["DATE", "Each numeric component is verbalized; month 6 comes from the config's month table.", "untis June do hazaar chhabbees"],
            ["TIME", "Hours and minutes are verbalized with configured time-unit words.", "teen bajkar pandrah minute"],
            ["TELEPHONE", "Each digit is verbalized separately.", "nau aath saat chhah paanch chaar teen do ek shunya"],
            ["ORDINAL", "Uses an explicit ordinal mapping when available, otherwise cardinal plus default suffix.", "paanchvan"],
        ], [28 * mm, 79 * mm, 63 * mm]))
    story += [Spacer(1, 7 * mm), callout("Trace output", "The API returns raw token/entity text, normalized text, entity class, attributes, context features, and the input tokens involved. This trace is useful for debugging and can become a research feature if it also records the exact universal, family, and language rule that produced each fragment.", LIGHT_BLUE)]
    story += [Spacer(1, 7 * mm), p("Caution about this example", "H2Audit"), p("The example explains intended behavior based on the active classifier and verbalization helpers. It should not be reported as benchmark output until it is run against a versioned test set and native-speaker-validated reference transcriptions.")]
    story.append(PageBreak())

    story += section("6. Configuration and language coverage", "The project contains one language configuration for each of the 22 Scheduled Languages. They provide a useful starting point for a multilingual resource, but their completeness differs across languages.")
    story.append(grid(
        ["Family", "Configured languages", "Current compiler use"],
        [
            ["Indo-Aryan", "Hindi, Bengali, Assamese, Gujarati, Marathi, Odia, Punjabi, Urdu, Konkani, Sanskrit, Nepali, Bodo, Dogri, Maithili, Kashmiri, Sindhi", "Used as the default family selection, but its YAML number-system settings are not used to generate rules."],
            ["Dravidian", "Tamil, Telugu, Kannada, Malayalam", "Family YAML is loaded, but its agglutinative morphology setting is not used by the compiler."],
            ["Tibeto-Burman", "Bodo, Manipuri", "Selected by a hard-coded language-to-family map."],
            ["Austroasiatic", "Santali", "Selected by a hard-coded language-to-family map."],
        ], [34 * mm, 73 * mm, 63 * mm]))
    story += [p("Implemented lexical coverage", "H2Audit")]
    story += bullets([
        "Many YAML files contain cardinal maps, ordinal maps, currency names, months, time words, and unit labels.",
        "The compiler directly uses only cardinal mappings. The server helpers read selected other lexical maps for date, time, currency, and ordinal output.",
        "The tokenizer explicitly recognizes Devanagari, Bengali, Tamil, Gurmukhi, Gujarati, Odia, Telugu, Kannada, Malayalam, Ol Chiki, and Meitei Mayek ranges, plus Latin, URLs, and numeric strings.",
        "Arabic-script language assets exist, but an Arabic-script tokenizer range is not included in the active ordered tokenizer patterns. This needs correction before claiming full script coverage.",
    ])
    story += [p("Why inheritance is still the best research direction", "H2Audit"), p("The shared Indic number system, common currency usage, script-specific numerals, and recurring semantic classes make cross-language grammar reuse plausible. The paper contribution must make that reuse executable: rule composition, explicit precedence, conflict detection, override rules, and measurable benefit for a held-out language.")]
    story.append(PageBreak())

    story += section("7. Verification, tests, and data audit", "Verification exists at several levels, but the project does not yet have a complete empirical evaluation loop.")
    story.append(grid(
        ["Layer", "What exists", "Audit assessment"],
        [
            ["Schema", "SIR JSON schema validation checks entity class and selected attributes.", "Useful contract; only applied when SIRTransformer is called."],
            ["Graph", "Empty-graph and epsilon-cycle checks; basic composition fuzz cases.", "Useful smoke checks, not a proof of linguistic correctness."],
            ["Unit/integration", "Tests cover tokenizer behavior, contextual features, classifier examples, one cardinal per language, serialization, and a simple end-to-end cardinal case.", "Good prototype tests; limited semantic and multilingual coverage."],
            ["Property based", "Hypothesis tests assert that arbitrary strings do not crash key stages.", "Good robustness baseline; not an accuracy benchmark."],
            ["Dataset pipeline", "Registry, download/manual acquisition, preprocessing, deduplication, schema validation, splits, and statistics.", "Infrastructure is present but data coverage is insufficient for claims across 22 languages."],
        ], [35 * mm, 76 * mm, 59 * mm]))
    story += [p("Current dataset evidence", "H2Audit")]
    story.append(callout("What the checked statistics report says", "13,154 processed samples, all labelled hi. The only populated entity categories are CODE_MIXED_TEXT (8,999) and ABBREVIATION (4,155). The report lists CARDINAL, DATE, TIME, CURRENCY, MEASURE, TELEPHONE, ORDINAL, URL, and other classes as missing. This means no current benchmark evidence supports the system's primary structured-normalization claims.", LIGHT_RED))
    story += [Spacer(1, 7 * mm), p("Audit limitation", "H2Audit"), p("The test suite could not be executed in the review environment because its available Python interpreter did not include pytest and the shell was denied changing into the workspace. This report therefore describes the test code and does not claim a fresh passing test run.")]
    story.append(PageBreak())

    story += section("8. Research novelty: defensible positioning", "A publishable paper should not claim that FST normalization itself is new. Existing systems already provide multilingual WFST text normalization, grammar customization, graph archives, and hybrid neural approaches.")
    story += [p("Do not claim", "H2Audit")]
    story += bullets([
        "The first FST system for text normalization.",
        "The first multilingual FST normalizer.",
        "The first Indic WFST normalizer - published Indic work already covers 11 languages.",
        "A verified 22-language normalizer - that evidence does not currently exist in the repository.",
    ])
    story += [p("A credible contribution", "H2Audit")]
    story.append(callout("Proposed paper thesis", "A provenance-aware, verifier-gated grammar inheritance method for low-resource Indic text normalization: universal and family rules are inherited by a target language; candidate language-specific rules are proposed from few examples; a symbolic verifier checks them; and every normalization reports which rule layer produced it.", LIGHT_TEAL))
    story += [Spacer(1, 5 * mm)]
    story.append(grid(
        ["Method component", "Research value"],
        [
            ["Rule provenance", "Each output fragment identifies universal, family, or language-specific origin. This makes error analysis and human review concrete."],
            ["Conflict-aware composition", "When inherited rules overlap, the compiler detects conflicts and requires an explicit precedence or exception rule."],
            ["Verifier-gated induction", "An LLM may propose candidate grammar fragments, but it cannot deploy them unless they satisfy type, graph, ambiguity, and regression constraints."],
            ["Few-shot transfer", "A held-out language starts from family inheritance and adds a measured small exception set."],
            ["Indic benchmark", "A native-speaker-validated dataset across scripts and semantic classes would itself be valuable research infrastructure."],
        ], [56 * mm, 114 * mm]))
    story.append(PageBreak())

    story += section("9. Evaluation plan for a paper", "The paper needs measurable hypotheses. The most convincing evaluation is leave-one-language-out transfer within a family.")
    story += [p("Core experiment", "H2Audit")]
    story.append(grid(
        ["Stage", "Design"],
        [
            ["Hold out language", "Remove one target language's executable grammar and test examples."],
            ["Inherit", "Compile universal plus family grammar only."],
            ["Adapt", "Add a controlled budget of 10, 50, and 100 target-language examples or human-approved exception rules."],
            ["Compare", "Compare with no inheritance, an independently authored WFST, a neural/sequence model baseline, and unverified LLM-generated rules."],
            ["Measure", "Exact match by semantic class; coverage; latency; grammar size; number of target-specific rules; native-speaker review time; rejected invalid candidate rules."],
        ], [42 * mm, 128 * mm]))
    story += [p("Minimum benchmark design", "H2Audit")]
    story += bullets([
        "At least several representative languages from each family, including different scripts and a low-resource language.",
        "Separate train/development/test splits without duplicate written-normalized pairs across splits.",
        "Balanced semantic classes: cardinal, ordinal, decimal, date, time, currency, measurement, telephone, URL/email, code-mixed text, and script-specific digits.",
        "Native-speaker review of both reference outputs and error categories.",
        "Ablations: remove family rules, remove verifier, remove provenance conflict checks, and remove LLM suggestions.",
    ])
    story += [p("Success criteria", "H2Audit")]
    story.append(callout("What would support the research claim", "Show that inheritance reaches comparable accuracy with fewer target-language rules/examples, that verifier gating prevents a measurable number of incorrect candidate rules, and that provenance makes error correction faster or more reliable. If those outcomes do not hold, report that honestly; the experiment is still a valid research test.", LIGHT_BLUE))
    story.append(PageBreak())

    story += section("10. Mentor-facing summary", "Use a narrow, testable claim instead of broad novelty language.")
    story.append(callout("Suggested explanation", "We are not claiming FST text normalization is new. We are studying whether a provenance-aware grammar inheritance system can transfer reusable universal and language-family rules to low-resource Indic languages, then safely add a small number of language-specific exceptions. Candidate induced rules are verified before deployment, and each result can explain the rule layer that produced it.", LIGHT_TEAL))
    story += [Spacer(1, 7 * mm), p("Immediate implementation priorities", "H2Audit")]
    story.append(grid(
        ["Priority", "Why it matters"],
        [
            ["Make universal + family rules executable", "This is required before claiming hierarchical grammar composition."],
            ["Compile semantic classes into FSTs", "Move dates, time, currency, units, and number decomposition from ad hoc server helpers into the grammar system."],
            ["Add a genuine safe isolation boundary", "Replace direct exec before exposing candidate code to users or calling it a sandbox."],
            ["Connect datasets to evaluation", "Produce reproducible accuracy tables, per-class errors, and cross-language results."],
            ["Validate language assets with speakers", "A language YAML is only a hypothesis until reviewed and tested."],
            ["Implement provenance and conflict reports", "This is the clearest differentiating research feature."],
        ], [57 * mm, 113 * mm]))
    story += [p("Final takeaway", "H2Audit"), p("The system already has a useful educational and engineering foundation. The research opportunity is to turn its stated layered architecture into an executable, measurable, and auditable grammar-transfer method. That is the difference between a multilingual demo and a defensible paper.")]
    story += [Spacer(1, 8 * mm), p("Selected references", "H2Audit")]
    refs = [
        "NVIDIA NeMo Text Processing. WFST text and inverse-text normalization, grammar customization, and deployment documentation: https://github.com/NVIDIA/NeMo-text-processing",
        "Gupta et al. (2022). indic-punct: automatic punctuation restoration and inverse text normalization for Indic languages: https://arxiv.org/abs/2203.16825",
        "Zupon, Crew, and Ritchie (2021). Text Normalization for Low-Resource Languages of Africa: https://research.google/pubs/text-normalization-for-low-resource-languages-of-africa/",
        "Project sources reviewed: README.md; config/; src/; tests/; dataset_pipeline/; datasets/dataset_statistics.json.",
    ]
    for ref in refs:
        story.append(p(ref, "Small"))

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(OUTPUT)


if __name__ == "__main__":
    build()
