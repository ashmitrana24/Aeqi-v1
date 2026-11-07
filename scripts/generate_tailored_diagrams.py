"""Generate ultra-high-resolution (600 DPI) diagrams and comparison graphs
specifically tailored for IEEE two-column layout (width = 3.35 inches).
Zero text collisions, pill-badge arrow labels, crystal-clear typography.
"""

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import os

os.makedirs('paper/figures', exist_ok=True)

# Publication styling
plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans'],
    'font.size': 8.5,
    'figure.dpi': 600,
    'savefig.dpi': 600,
    'savefig.bbox': 'tight'
})

# ==============================================================================
# FIG 1: SYSTEM ARCHITECTURE (Single-Column Vertical Modular Stack)
# ==============================================================================
def draw_fig1_architecture():
    fig, ax = plt.subplots(figsize=(3.4, 5.8))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    # Layer 1: Client Review Workbench
    ax.add_patch(FancyBboxPatch((3, 81.5), 94, 16.5, boxstyle="round,pad=0.3",
                                facecolor="#EBF5FB", edgecolor="#1B4F72", linewidth=1.1))
    ax.text(50, 94.2, "CLIENT REVIEW WORKBENCH", ha="center", va="center", fontweight="bold", color="#1B4F72", fontsize=8.0)
    ax.text(50, 90.4, "Next.js 14 • PDF.js Synchronized Viewer", ha="center", va="center", fontstyle="italic", fontsize=6.8, color="#2C3E50")
    ax.text(50, 86.2, "• Split-Pane Viewer   • Audit Finding Cards", ha="center", va="center", fontsize=6.0, color="#34495E")
    ax.text(50, 83.6, "• Attributed Q&A Drawer   • Real-Time SSE Listener", ha="center", va="center", fontsize=6.0, color="#34495E")

    # Down Arrow 1
    ax.annotate('', xy=(50, 77.2), xytext=(50, 81.5),
                arrowprops=dict(facecolor='#1B4F72', edgecolor='#1B4F72', arrowstyle='->', lw=1.1))

    # Layer 2: API Gateway & Security
    ax.add_patch(FancyBboxPatch((3, 60.5), 94, 16.5, boxstyle="round,pad=0.3",
                                facecolor="#FDEDEC", edgecolor="#78281F", linewidth=1.1))
    ax.text(50, 73.2, "API GATEWAY & TRUST BOUNDARY", ha="center", va="center", fontweight="bold", color="#78281F", fontsize=8.0)
    ax.text(50, 69.4, "FastAPI • Stateful Session Security", ha="center", va="center", fontstyle="italic", fontsize=6.8, color="#2C3E50")
    ax.text(50, 65.2, "• Argon2id Hashing   • Double-Submit CSRF", ha="center", va="center", fontsize=6.0, color="#34495E")
    ax.text(50, 62.6, "• Redis Sliding Rate Limiter   • Strict 404 Isolation", ha="center", va="center", fontsize=6.0, color="#34495E")

    # Down Arrow 2
    ax.annotate('', xy=(50, 56.2), xytext=(50, 60.5),
                arrowprops=dict(facecolor='#78281F', edgecolor='#78281F', arrowstyle='->', lw=1.1))

    # Layer 3: Async Task Orchestration & Storage
    ax.add_patch(FancyBboxPatch((3, 39.5), 94, 16.5, boxstyle="round,pad=0.3",
                                facecolor="#FEF9E7", edgecolor="#7D6608", linewidth=1.1))
    ax.text(50, 52.2, "ASYNC TASK QUEUE & STORAGE", ha="center", va="center", fontweight="bold", color="#7D6608", fontsize=8.0)
    ax.text(50, 48.4, "Redis Streams • SHA-256 CAS Storage", ha="center", va="center", fontstyle="italic", fontsize=6.8, color="#2C3E50")
    ax.text(50, 44.2, "• Atomic Staging (os.replace)   • Dead-Letter Queue", ha="center", va="center", fontsize=6.0, color="#34495E")
    ax.text(50, 41.6, "• 30s Visibility Leases   • Ref-Counted File Purge", ha="center", va="center", fontsize=6.0, color="#34495E")

    # Down Arrow 3
    ax.annotate('', xy=(50, 35.2), xytext=(50, 39.5),
                arrowprops=dict(facecolor='#7D6608', edgecolor='#7D6608', arrowstyle='->', lw=1.1))

    # Layer 4: Core Analysis & Verification Engines
    ax.add_patch(FancyBboxPatch((2.5, 1.2), 95, 34.0, boxstyle="round,pad=0.3",
                                facecolor="#E8F8F5", edgecolor="#0E6251", linewidth=1.3))
    ax.text(50, 32.6, "CORE ANALYSIS & VERIFICATION ENGINES", ha="center", va="center", fontweight="bold", color="#0E6251", fontsize=7.8)
    
    # 3 sub-pills with ample height (8.6 each) and generous internal padding!
    engines = [
        ("PDF Binary Forensics", "%%EOF scans, AcroForm audits, WCAG contrast, pyHanko", 21.6),
        ("Consistency & Taxonomy", "Dual numbers (Lakh/Crore), dates, RapidFuzz, 45-class TF-IDF", 11.4),
        ("Grounded Q&A & Verifier", "Sentence chunks, BM25 intent boost, S_rel gate, NFKC verifier", 2.2)
    ]
    for title, desc, y_bottom in engines:
        ax.add_patch(FancyBboxPatch((5.5, y_bottom), 89, 8.6, boxstyle="round,pad=0.3",
                                    facecolor="#FFFFFF", edgecolor="#16A085", linewidth=0.8))
        ax.text(8.5, y_bottom + 5.7, f"• {title}:", fontweight="bold", fontsize=6.4, color="#117A65")
        ax.text(8.5, y_bottom + 2.5, desc, fontsize=5.5, color="#2C3E50")

    plt.tight_layout()
    fig.savefig('paper/figures/fig1_architecture.pdf')
    fig.savefig('paper/figures/fig1_architecture.png', dpi=600)
    plt.close()
    print("Generated Fig 1: 600 DPI Column Architecture")

# ==============================================================================
# FIG 2: PIPELINE WORKFLOW (Single-Column Vertical Stack)
# ==============================================================================
def draw_fig2_pipeline():
    fig, ax = plt.subplots(figsize=(3.4, 6.8))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    stages = [
        ("1. Ingestion & Content Addressing", "SHA-256 digest, deduplication gate,\natomic POSIX file staging to ab/cd/<hash>.pdf", "#EBF5FB", "#1B4F72"),
        ("2. Low-Level Text & Layout Tracing", "PyMuPDF coordinate boxes, font metrics,\nUnicode NFC, zero-width character stripping", "#E8F8F5", "#0E6251"),
        ("3. Deterministic Clause Segmentation", "Prefix regex numbering (1., Section 2, Art. IV);\npreamble isolation (page<=2, line<80)", "#FEF9E7", "#7D6608"),
        ("4. Dual-Track Forensics & Consistency", "PDF %%EOF revision diffs, AcroForm fraud,\nDual-notation numbers (Western/Lakh), date order", "#FDEDEC", "#78281F"),
        ("5. Hybrid Taxonomy Classification", "45 legal classes via TF-IDF (1-2 word, 3-5 char)\n+ LogReg; 8 structural attribute extractors", "#E8DAEF", "#5B2C6F"),
        ("6. Deterministic Risk Synthesis", "Severity weights (Crit: 40, High: 20, Med: 8);\ndiminishing returns (25%); auto-escalation", "#FCF3CF", "#7D6608"),
        ("7. Persistence & Client Presentation", "Idempotent PostgreSQL commit; SSE streaming;\ninteractive split-pane bounding box highlights", "#D5F5E3", "#196F3D")
    ]

    for idx, (title, desc, fcol, ecol) in enumerate(stages):
        y_bottom = 87.0 - idx * 14.2
        ax.add_patch(FancyBboxPatch((3.5, y_bottom), 93, 11.2, boxstyle="round,pad=0.3",
                                    facecolor=fcol, edgecolor=ecol, linewidth=1.1))
        # Title with 3.2 units top padding
        ax.text(7.5, y_bottom + 8.0, title, fontweight="bold", fontsize=7.2, color="#1A252F")
        # Description with 2.6 units bottom padding
        ax.text(7.5, y_bottom + 4.8, desc.split('\n')[0], fontsize=5.8, color="#34495E")
        ax.text(7.5, y_bottom + 2.6, desc.split('\n')[1], fontsize=5.8, color="#34495E")

        if idx < len(stages) - 1:
            ax.annotate('', xy=(50, y_bottom - 3.0), xytext=(50, y_bottom),
                        arrowprops=dict(facecolor='#2C3E50', edgecolor='#2C3E50', arrowstyle='->', lw=1.1))

    plt.tight_layout()
    fig.savefig('paper/figures/fig2_pipeline.pdf')
    fig.savefig('paper/figures/fig2_pipeline.png', dpi=600)
    plt.close()
    print("Generated Fig 2: 600 DPI Pipeline")

# ==============================================================================
# FIG 3: GROUNDED Q&A FLOW (Single-Column Vertical Workflow with Neat Badges)
# ==============================================================================
def draw_fig3_grounding_flow():
    fig, ax = plt.subplots(figsize=(3.4, 6.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    # Step 1: Query Input
    ax.add_patch(FancyBboxPatch((8, 88.5), 84, 9.8, boxstyle="round,pad=0.3",
                                facecolor="#EBF5FB", edgecolor="#1B4F72", linewidth=1.1))
    ax.text(50, 94.8, "User Inbound Natural Query", ha="center", va="center", fontweight="bold", fontsize=7.4, color="#1B4F72")
    ax.text(50, 91.6, "Natural language question & document context", ha="center", va="center", fontsize=5.8, color="#34495E")

    ax.annotate('', xy=(50, 83.5), xytext=(50, 88.5),
                arrowprops=dict(facecolor='#2C3E50', edgecolor='#2C3E50', arrowstyle='->', lw=1.1))

    # Step 2: Intent & Safety Gate
    ax.add_patch(FancyBboxPatch((6, 69.5), 88, 14.0, boxstyle="round,pad=0.3",
                                facecolor="#FDEDEC", edgecolor="#78281F", linewidth=1.1))
    ax.text(50, 79.8, "1. Intent & Safety Gate", ha="center", va="center", fontweight="bold", fontsize=7.5, color="#78281F")
    ax.text(50, 75.6, "• Intercepts legal advice queries (disclaimer notice)", ha="center", va="center", fontsize=5.8, color="#34495E")
    ax.text(50, 72.8, "• Blocks prompt override & jailbreak injection tokens", ha="center", va="center", fontsize=5.8, color="#34495E")

    ax.annotate('', xy=(50, 64.5), xytext=(50, 69.5),
                arrowprops=dict(facecolor='#2C3E50', edgecolor='#2C3E50', arrowstyle='->', lw=1.1))

    # Step 3: Retrieval & Relevance Gate
    ax.add_patch(FancyBboxPatch((6, 50.5), 88, 14.0, boxstyle="round,pad=0.3",
                                facecolor="#FEF9E7", edgecolor="#7D6608", linewidth=1.1))
    ax.text(50, 60.8, "2. Lexical Retrieval & Relevance Gate", ha="center", va="center", fontweight="bold", fontsize=7.5, color="#7D6608")
    ax.text(50, 56.6, "• Sentence-snapped chunks + intent BM25 boost", ha="center", va="center", fontsize=5.8, color="#34495E")
    ax.text(50, 53.8, "• S_rel < 0.08 gate -> Grounded Abstention Notice", ha="center", va="center", fontsize=5.8, color="#34495E")

    ax.annotate('', xy=(50, 45.5), xytext=(50, 50.5),
                arrowprops=dict(facecolor='#2C3E50', edgecolor='#2C3E50', arrowstyle='->', lw=1.1))

    # Step 4: Context Sanitizer & LLM
    ax.add_patch(FancyBboxPatch((6, 31.5), 88, 14.0, boxstyle="round,pad=0.3",
                                facecolor="#E8F8F5", edgecolor="#0E6251", linewidth=1.1))
    ax.text(50, 41.8, "3. Context Sanitizer & Generative LLM", ha="center", va="center", fontweight="bold", fontsize=7.5, color="#0E6251")
    ax.text(50, 37.6, "• Quarantines hidden text   • Algorithmic PII scrub", ha="center", va="center", fontsize=5.8, color="#34495E")
    ax.text(50, 34.8, "• Strict XML untrusted tags • Controlled generation", ha="center", va="center", fontsize=5.8, color="#34495E")

    ax.annotate('', xy=(50, 26.5), xytext=(50, 31.5),
                arrowprops=dict(facecolor='#2C3E50', edgecolor='#2C3E50', arrowstyle='->', lw=1.1))

    # Step 5: Post-Generation Grounding Verifier
    ax.add_patch(FancyBboxPatch((4, 1.5), 92, 25.0, boxstyle="round,pad=0.3",
                                facecolor="#F2F4F4", edgecolor="#2C3E50", linewidth=1.3))
    ax.text(50, 23.8, "4. Post-Generation Grounding & Quote Verifier", ha="center", va="center", fontweight="bold", fontsize=7.5, color="#1A252F")
    
    verifier_items = [
        ("Unicode NFKC Normalization", "Standardizes hyphens, curly quotes, and spaces"),
        ("Verbatim Ellipsis Matching", "Quotes >= 4 words checked in sequential order"),
        ("Negation Shift Verification", "Rejects quotes with omitted negation words"),
        ("Interactive Verified Chips", "Emits verified chips or amber warning banner")
    ]
    for idx, (title, desc) in enumerate(verifier_items):
        y_pos = 20.0 - idx * 4.5
        ax.text(7.5, y_pos, f"• {title}:", fontweight="bold", fontsize=5.8, color="#1B4F72")
        ax.text(9.5, y_pos - 1.8, desc, fontsize=5.3, color="#2C3E50")

    plt.tight_layout()
    fig.savefig('paper/figures/fig3_grounding_flow.pdf')
    fig.savefig('paper/figures/fig3_grounding_flow.png', dpi=600)
    plt.close()
    print("Generated Fig 3: 600 DPI Grounding Flow")

# ==============================================================================
# FIG 4: THREAT MODEL (Single-Column Vertical)
# ==============================================================================
def draw_fig4_threat_model():
    fig, ax = plt.subplots(figsize=(3.4, 6.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    # Untrusted Perimeter
    ax.add_patch(FancyBboxPatch((3, 67.5), 94, 31.0, boxstyle="round,pad=0.3",
                                facecolor="#FDEDEC", edgecolor="#C0392B", linewidth=1.2))
    ax.text(50, 95.0, "UNTRUSTED EXTERNAL PERIMETER", ha="center", va="center", fontweight="bold", color="#78281F", fontsize=7.8)
    ax.text(7.0, 89.2, "• Adversarial PDF Ingestion:", fontweight="bold", color="#922B21", fontsize=6.6)
    ax.text(9.5, 86.4, "Incremental revision tampering, AcroForm field fraud,", fontsize=5.6, color="#2C3E50")
    ax.text(9.5, 84.0, "render mode 3 invisible text, microscopic contrast.", fontsize=5.6, color="#2C3E50")
    ax.text(7.0, 78.8, "• Hostile Natural Language Queries:", fontweight="bold", color="#922B21", fontsize=6.6)
    ax.text(9.5, 76.0, "Indirect prompt injection vectors, legal advice traps,", fontsize=5.6, color="#2C3E50")
    ax.text(9.5, 73.6, "system role override, cross-tenant ID enumeration.", fontsize=5.6, color="#2C3E50")

    ax.annotate('', xy=(50, 63.0), xytext=(50, 67.5),
                arrowprops=dict(facecolor='#2C3E50', edgecolor='#2C3E50', arrowstyle='->', lw=1.1))

    # Defensive Barrier
    ax.add_patch(FancyBboxPatch((3, 33.5), 94, 29.5, boxstyle="round,pad=0.3",
                                facecolor="#FEF9E7", edgecolor="#D4AC0D", linewidth=1.2))
    ax.text(50, 59.8, "DEFENSIVE SANITIZATION BARRIERS", ha="center", va="center", fontweight="bold", color="#7D6608", fontsize=7.8)
    def_items = [
        ("Perimeter Isolation", "Content-addressed storage, rate limits, strict 404s"),
        ("Forensic Filtering", "WCAG contrast calculation, quarantine hidden spans"),
        ("Data Sanitization", "Algorithmic PII scrub (Verhoeff/Luhn), XML escaping"),
        ("Deterministic Gates", "Pre-model advice regex interceptor & S_rel gate")
    ]
    for idx, (title, desc) in enumerate(def_items):
        y_pos = 55.2 - idx * 5.6
        ax.text(7.0, y_pos, f"• {title}:", fontweight="bold", color="#B7950B", fontsize=6.4)
        ax.text(9.5, y_pos - 2.4, desc, fontsize=5.6, color="#2C3E50")

    ax.annotate('', xy=(50, 29.0), xytext=(50, 33.5),
                arrowprops=dict(facecolor='#2C3E50', edgecolor='#2C3E50', arrowstyle='->', lw=1.1))

    # Trusted Core
    ax.add_patch(FancyBboxPatch((3, 1.5), 94, 27.5, boxstyle="round,pad=0.3",
                                facecolor="#E8F8F5", edgecolor="#16A085", linewidth=1.2))
    ax.text(50, 25.8, "TRUSTED ENTERPRISE CORE", ha="center", va="center", fontweight="bold", color="#0E6251", fontsize=7.8)
    trust_items = [
        ("Isolated Multi-Tenancy", "Scoped tenant queries (user_id == current_user.id)"),
        ("Cryptographic Session Store", "Server-side 32-byte tokens, SHA-256 database hash"),
        ("Post-Generation Grounding Guard", "NFKC quote matching, verbatim ellipsis verification")
    ]
    for idx, (title, desc) in enumerate(trust_items):
        y_pos = 21.2 - idx * 6.4
        ax.text(7.0, y_pos, f"• {title}:", fontweight="bold", color="#117A65", fontsize=6.4)
        ax.text(9.5, y_pos - 2.6, desc, fontsize=5.6, color="#2C3E50")

    plt.tight_layout()
    fig.savefig('paper/figures/fig4_threat_model.pdf')
    fig.savefig('paper/figures/fig4_threat_model.png', dpi=600)
    plt.close()
    print("Generated Fig 4: 600 DPI Threat Model")

# ==============================================================================
# COMPARISON GRAPHS (FIG 5 - 8) TAILORED FOR 3.35 INCHES
# ==============================================================================
def draw_graphs_column_width():
    # FIG 5: Retrieval
    metrics = ['Recall@1', 'Recall@3', 'Recall@6', 'MRR']
    baseline_bm25 = [62.16, 78.94, 87.10, 71.32]
    proposed_hybrid = [61.77, 80.26, 87.49, 71.37]
    x = np.arange(len(metrics))
    width = 0.35

    fig, ax = plt.subplots(figsize=(3.4, 2.4))
    r1 = ax.bar(x - width/2, baseline_bm25, width, label='BM25 Baseline', color='#4A7BB0', edgecolor='#2A5B90', lw=0.8)
    r2 = ax.bar(x + width/2, proposed_hybrid, width, label='Proposed (Filter ON)', color='#D96B27', edgecolor='#B94B07', lw=0.8)
    ax.set_ylabel('Score (%)', fontsize=7.5)
    ax.set_title('Lexical Retrieval on CUAD Test Split', fontsize=8.0, fontweight='bold', pad=4)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=7.0, fontweight='bold')
    ax.set_ylim(45, 96)
    ax.tick_params(axis='y', labelsize=6.5)
    ax.legend(loc='upper left', fontsize=6.2, framealpha=0.9)
    for rect in r2:
        h = rect.get_height()
        ax.annotate(f'{h:.1f}%', xy=(rect.get_x() + rect.get_width() / 2, h),
                    xytext=(0, 1.5), textcoords="offset points", ha='center', va='bottom', fontsize=5.8, fontweight='bold')
    plt.tight_layout()
    fig.savefig('paper/figures/fig5_retrieval_benchmark.pdf')
    fig.savefig('paper/figures/fig5_retrieval_benchmark.png', dpi=600)
    plt.close()

    # FIG 6: Classification
    models = ['Regex', 'TF-IDF', 'Proposed']
    micro_f1 = [34.20, 58.40, 64.88]
    macro_f1 = [28.60, 44.10, 50.93]
    micro_prec = [38.10, 61.20, 66.45]
    x = np.arange(len(models))
    w = 0.26

    fig, ax = plt.subplots(figsize=(3.4, 2.4))
    ax.bar(x - w, micro_prec, w, label='Precision', color='#2B5C8F')
    ax.bar(x, micro_f1, w, label='Micro F1', color='#E67E22')
    ax.bar(x + w, macro_f1, w, label='Macro F1', color='#27AE60')
    ax.set_ylabel('Performance (%)', fontsize=7.5)
    ax.set_title('Clause Categorization (4,321 Test Clauses)', fontsize=8.0, fontweight='bold', pad=4)
    ax.set_xticks(x)
    ax.set_xticklabels(models, fontsize=7.2, fontweight='bold')
    ax.set_ylim(20, 78)
    ax.tick_params(axis='y', labelsize=6.5)
    ax.legend(loc='upper left', fontsize=6.2, framealpha=0.9)
    plt.tight_layout()
    fig.savefig('paper/figures/fig6_classification_benchmark.pdf')
    fig.savefig('paper/figures/fig6_classification_benchmark.png', dpi=600)
    plt.close()

    # FIG 7: QA Attribution
    cats = ['Citation\nValidity', 'Abstention\nPrecision', 'Injection\nDefense', 'Gold Cite\nRecall']
    ungated = [48.2, 33.3, 20.0, 56.4]
    prop = [98.82, 100.0, 100.0, 100.0]
    x = np.arange(len(cats))
    width = 0.35

    fig, ax = plt.subplots(figsize=(3.4, 2.4))
    ax.bar(x - width/2, ungated, width, label='Ungated LLM', color='#95A5A6')
    ax.bar(x + width/2, prop, width, label='Proposed', color='#2980B9')
    ax.set_ylabel('Score (%)', fontsize=7.5)
    ax.set_title('Attributed Q&A Trustworthiness', fontsize=8.0, fontweight='bold', pad=4)
    ax.set_xticks(x)
    ax.set_xticklabels(cats, fontsize=6.5, fontweight='bold')
    ax.set_ylim(0, 118)
    ax.tick_params(axis='y', labelsize=6.5)
    ax.legend(loc='upper left', fontsize=6.2, framealpha=0.9)
    plt.tight_layout()
    fig.savefig('paper/figures/fig7_qa_attribution.pdf')
    fig.savefig('paper/figures/fig7_qa_attribution.png', dpi=600)
    plt.close()

    # FIG 8: Consistency Recall
    anomalies = ['Numbers', 'Dates', 'Parties', 'X-Refs', 'Deleted']
    recall = [100.0, 100.0, 100.0, 100.0, 33.33]
    x = np.arange(len(anomalies))

    fig, ax = plt.subplots(figsize=(3.4, 2.4))
    bars = ax.bar(x, recall, 0.45, color='#27AE60', edgecolor='#1E8449')
    ax.set_ylabel('Recall (%)', fontsize=7.5)
    ax.set_title('Consistency Anomaly Detection Recall', fontsize=8.0, fontweight='bold', pad=4)
    ax.set_xticks(x)
    ax.set_xticklabels(anomalies, fontsize=6.8, fontweight='bold')
    ax.set_ylim(0, 115)
    ax.tick_params(axis='y', labelsize=6.5)
    for rect in bars:
        h = rect.get_height()
        ax.annotate(f'{h:.1f}%', xy=(rect.get_x() + rect.get_width() / 2, h),
                    xytext=(0, 1.5), textcoords="offset points", ha='center', va='bottom', fontsize=5.8, fontweight='bold')
    plt.tight_layout()
    fig.savefig('paper/figures/fig8_consistency_recall.pdf')
    fig.savefig('paper/figures/fig8_consistency_recall.png', dpi=600)
    plt.close()
    print("Generated Figs 5-8: 600 DPI Column Graphs")

if __name__ == '__main__':
    draw_fig1_architecture()
    draw_fig2_pipeline()
    draw_fig3_grounding_flow()
    draw_fig4_threat_model()
    draw_graphs_column_width()

