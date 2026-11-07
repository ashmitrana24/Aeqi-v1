"""Generate enlarged, self-explanatory architectural and pipeline diagrams
for the revised research paper in high-resolution (300 DPI PNG and vector PDF).
Addresses supervisor feedback 2.2 and 2.5.
"""

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, ArrowStyle
import os

os.makedirs('paper/figures', exist_ok=True)

plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans'],
    'font.size': 9.5,
    'figure.dpi': 300,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight'
})

# ==============================================================================
# FIG 1: ENLARGED, SELF-EXPLANATORY SYSTEM ARCHITECTURE
# ==============================================================================
def draw_fig1_architecture():
    fig, ax = plt.subplots(figsize=(10.5, 6.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')
    
    # Background Canvas / Boundary
    ax.add_patch(FancyBboxPatch((0.5, 0.5), 99, 99, boxstyle="round,pad=0.2", 
                                facecolor="#F8F9FA", edgecolor="#BDC3C7", linewidth=1.2))
    
    # 1. CLIENT WORKBENCH LAYER (Top Left)
    ax.add_patch(FancyBboxPatch((2, 68), 28, 29, boxstyle="round,pad=0.4", 
                                facecolor="#EBF5FB", edgecolor="#2980B9", linewidth=1.5))
    ax.text(16, 94.5, "CLIENT INTERFACE LAYER", ha="center", va="center", fontweight="bold", color="#1B4F72", fontsize=11)
    ax.text(16, 91.5, "Interactive Review Workbench (Next.js)", ha="center", va="center", fontstyle="italic", fontsize=9)
    
    wb_items = [
        "• PDF.js Visual Document Viewer",
        "• Synchronized Split-Pane Review",
        "• Interactive Finding Audit Cards",
        "• Attributed Q&A Drawer Interface",
        "• Real-Time SSE Stream Listener",
        "• Client CSRF Token Injector"
    ]
    for idx, item in enumerate(wb_items):
        ax.text(3.5, 87 - idx*3.5, item, va="center", fontsize=8.8, color="#2C3E50")
        
    # 2. SECURITY & GATEWAY PERIMETER (Top Middle)
    ax.add_patch(FancyBboxPatch((33, 68), 31, 29, boxstyle="round,pad=0.4", 
                                facecolor="#FDEDEC", edgecolor="#C0392B", linewidth=1.5))
    ax.text(48.5, 94.5, "GATEWAY & SECURITY PERIMETER", ha="center", va="center", fontweight="bold", color="#78281F", fontsize=11)
    ax.text(48.5, 91.5, "Authentication & Trust Boundary (FastAPI)", ha="center", va="center", fontstyle="italic", fontsize=9)
    
    sec_items = [
        "• Stateful PostgreSQL Session Auth",
        "• Argon2id Hashing + Server Peppering",
        "• Double-Submit Anti-CSRF Cookie Guard",
        "• Multi-Tier Sliding Rate Limiter (Redis)",
        "• Strict 404 Policy (Zero ID Leaks)",
        "• PII Sanitizer (Verhoeff & Luhn Check)"
    ]
    for idx, item in enumerate(sec_items):
        ax.text(34.5, 87 - idx*3.5, item, va="center", fontsize=8.8, color="#2C3E50")
        
    # 3. ASYNC ORCHESTRATION & STORAGE (Top Right)
    ax.add_patch(FancyBboxPatch((67, 68), 31, 29, boxstyle="round,pad=0.4", 
                                facecolor="#FEF9E7", edgecolor="#D4AC0D", linewidth=1.5))
    ax.text(82.5, 94.5, "STORAGE & QUEUEING ENGINE", ha="center", va="center", fontweight="bold", color="#7D6608", fontsize=11)
    ax.text(82.5, 91.5, "Content Addressing & Task Streaming", ha="center", va="center", fontstyle="italic", fontsize=9)
    
    st_items = [
        "• SHA-256 Content-Addressed Storage",
        "• POSIX-Atomic File Staging (os.replace)",
        "• Two-Level Sharded Tree (ab/cd/<hash>)",
        "• Redis Streams (cg:jobs) Consumer Groups",
        "• 30s Lease Auto-Claim & Dead-Letter Q",
        "• Ref-Counted Physical Deletion"
    ]
    for idx, item in enumerate(st_items):
        ax.text(68.5, 87 - idx*3.5, item, va="center", fontsize=8.8, color="#2C3E50")
        
    # 4. CORE ANALYSIS & PROCESSING ENGINES (Middle & Bottom)
    ax.add_patch(FancyBboxPatch((2, 5), 96, 58, boxstyle="round,pad=0.4", 
                                facecolor="#E8F8F5", edgecolor="#16A085", linewidth=1.8))
    ax.text(50, 60.5, "CORE ANALYSIS, FORENSIC VERIFICATION & GROUNDED Q&A ENGINES", 
            ha="center", va="center", fontweight="bold", color="#0E6251", fontsize=12)
    
    # Sub-box 1: PDF Forensics
    ax.add_patch(FancyBboxPatch((3.5, 8), 29.5, 49, boxstyle="round,pad=0.3", 
                                facecolor="#FFFFFF", edgecolor="#1ABC9C", linewidth=1.2))
    ax.text(18.25, 54.5, "1. PDF Binary Forensics", ha="center", va="center", fontweight="bold", color="#117A65", fontsize=10.5)
    f_items = [
        ("Raw %%EOF Scanner", "Detects appended updates & revision history"),
        ("Token Sequence Differ", "difflib.SequenceMatcher extracts delta text"),
        ("AcroForm Overwrite Guard", "Flags modified non-empty field values"),
        ("Invisible Text Detector", "Spots render_mode 3, font < 2pt, off-page"),
        ("Dynamic WCAG Contrast", "Calculates ratio vs vector fills (< 1.5:1)"),
        ("pyHanko Signature Check", "Validates byte-ranges & DocMDP policies")
    ]
    for idx, (title, desc) in enumerate(f_items):
        ax.text(4.5, 49.5 - idx*7.2, f"• {title}:", fontweight="bold", fontsize=8.5, color="#17202A")
        ax.text(6.0, 47.0 - idx*7.2, desc, fontsize=7.8, color="#566573")

    # Sub-box 2: Consistency & Classification
    ax.add_patch(FancyBboxPatch((35, 8), 30, 49, boxstyle="round,pad=0.3", 
                                facecolor="#FFFFFF", edgecolor="#1ABC9C", linewidth=1.2))
    ax.text(50, 54.5, "2. Consistency & Taxonomy", ha="center", va="center", fontweight="bold", color="#117A65", fontsize=10.5)
    c_items = [
        ("Dual-Notation Number Audit", "Reconciles Western figures & Indian Lakh/Crore"),
        ("Scoped Date Ordering", "Differentiates execution vs retroactive dates"),
        ("Party Alias Resolution", "RapidFuzz similarity (>=85%) + suffix trim"),
        ("Clause Segmentation", "Prefix regex numbering + preamble gate"),
        ("45-Class Hybrid Model", "TF-IDF (1-2 word, 3-5 char) + Balanced LogReg"),
        ("8 Attribute Extractors", "Deterministic rule engines (returns None if unverified)")
    ]
    for idx, (title, desc) in enumerate(c_items):
        ax.text(36.0, 49.5 - idx*7.2, f"• {title}:", fontweight="bold", fontsize=8.5, color="#17202A")
        ax.text(37.5, 47.0 - idx*7.2, desc, fontsize=7.8, color="#566573")

    # Sub-box 3: Grounded Q&A Pipeline
    ax.add_patch(FancyBboxPatch((67, 8), 29.5, 49, boxstyle="round,pad=0.3", 
                                facecolor="#FFFFFF", edgecolor="#1ABC9C", linewidth=1.2))
    ax.text(81.75, 54.5, "3. Grounded Q&A & Verifier", ha="center", va="center", fontweight="bold", color="#117A65", fontsize=10.5)
    q_items = [
        ("Sentence-Snapped Chunks", "200-word windows snapped at punctuation"),
        ("Intent-Boosted BM25", "18-class intent classifier (+4.0 boost)"),
        ("Relative Relevance Gate", "Gates unanswerable queries (S_rel < 0.08)"),
        ("Strict XML Context Delimit", "Isolates contract excerpts within tags"),
        ("Hidden Text Quarantine", "Excludes forensic hidden text from prompts"),
        ("NFKC Quote & Negation Check", "Matches verbatim quotes & forbids dropped negations")
    ]
    for idx, (title, desc) in enumerate(q_items):
        ax.text(68.0, 49.5 - idx*7.2, f"• {title}:", fontweight="bold", fontsize=8.5, color="#17202A")
        ax.text(69.5, 47.0 - idx*7.2, desc, fontsize=7.8, color="#566573")

    # Connective Arrows
    arrow_props = dict(facecolor='#2C3E50', edgecolor='#1A252F', arrowstyle='->', lw=1.5)
    ax.annotate('', xy=(33, 82), xytext=(30, 82), arrowprops=arrow_props)
    ax.annotate('', xy=(67, 82), xytext=(64, 82), arrowprops=arrow_props)
    ax.annotate('', xy=(50, 63.5), xytext=(50, 68), arrowprops=arrow_props)
    
    plt.tight_layout()
    fig.savefig('paper/figures/fig1_architecture.pdf')
    fig.savefig('paper/figures/fig1_architecture.png')
    plt.close()
    print("Generated Fig 1: Architecture")

# ==============================================================================
# FIG 2: ENLARGED DOCUMENT PROCESSING PIPELINE & RISK AGGREGATION
# ==============================================================================
def draw_fig2_pipeline():
    fig, ax = plt.subplots(figsize=(6.5, 8.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')
    
    stages = [
        ("1. Ingestion & Content Addressing", 
         "Calculates SHA-256 digest on binary stream; checks deduplication cache;\nstages temporary file and executes atomic POSIX rename to ab/cd/<hash>.pdf.",
         "#EBF5FB", "#2980B9"),
        ("2. Low-Level Text & Layout Extraction", 
         "PyMuPDF extracts font metrics, render modes, coordinates, and vector fill paths;\napplies Unicode NFC normalization, zero-width space removal & space collapsing.",
         "#E8F8F5", "#16A085"),
        ("3. Deterministic Clause Segmentation", 
         "Partitions text via prefix numbering patterns (1., Section 2, Art. III);\nisolates preamble via operative transition check constrained to page<=2, line<80.",
         "#FEF9E7", "#D4AC0D"),
        ("4. Dual-Track Forensic & Consistency Audit", 
         "Track A (PDF Forensics): Raw %%EOF scans, AcroForm edit audits, WCAG contrast;\nTrack B (Consistency): Numeric figure-word parsing, date chronology, party aliases.",
         "#FADBD8", "#C0392B"),
        ("5. Hybrid Taxonomy Classification", 
         "Evaluates clauses across 45 legal categories via TF-IDF (1-2 word, 3-5 char)\nand class-balanced Logistic Regression; executes 8 deterministic attribute extractors.",
         "#E8DAEF", "#8E44AD"),
        ("6. Deterministic Risk Synthesis", 
         "Combines findings via weighted severity function (Critical: 40, High: 20, Med: 8);\napplies diminishing returns (25% on duplicates); auto-escalates on tamper.",
         "#FCF3CF", "#B7950B"),
        ("7. Persistence & Client Presentation", 
         "Commits extracted clauses, findings, and risk bands idempotently to PostgreSQL;\nstreams findings and renders interactive split-pane audit cards in web UI.",
         "#D5F5E3", "#27AE60")
    ]
    
    arrow_props = dict(facecolor='#34495E', edgecolor='#2C3E50', arrowstyle='->', lw=1.8)
    
    for idx, (title, desc, fcol, ecol) in enumerate(stages):
        y_top = 98 - idx * 13.8
        ax.add_patch(FancyBboxPatch((4, y_top - 10.5), 92, 10.5, boxstyle="round,pad=0.3",
                                    facecolor=fcol, edgecolor=ecol, linewidth=1.5))
        ax.text(6, y_top - 3.2, title, fontweight="bold", fontsize=10.5, color="#1A252F")
        ax.text(6, y_top - 7.5, desc, fontsize=8.2, color="#34495E", linespacing=1.2)
        
        # Draw connector arrow to next stage
        if idx < len(stages) - 1:
            ax.annotate('', xy=(50, y_top - 13.5), xytext=(50, y_top - 10.5), arrowprops=arrow_props)
            
    plt.tight_layout()
    fig.savefig('paper/figures/fig2_pipeline.pdf')
    fig.savefig('paper/figures/fig2_pipeline.png')
    plt.close()
    print("Generated Fig 2: Pipeline")

# ==============================================================================
# FIG 3: ENLARGED GROUNDED QUESTION-ANSWERING & VERIFICATION FLOW
# ==============================================================================
def draw_fig3_grounding_flow():
    fig, ax = plt.subplots(figsize=(10.5, 6.0))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')
    
    # User Query Box
    ax.add_patch(FancyBboxPatch((2, 65), 18, 25, boxstyle="round,pad=0.3",
                                facecolor="#EBF5FB", edgecolor="#2980B9", linewidth=1.5))
    ax.text(11, 85, "User Inbound Query", ha="center", va="center", fontweight="bold", fontsize=10, color="#1B4F72")
    ax.text(11, 75, "Natural language\nquestion text\n& session ID", ha="center", va="center", fontsize=8.5, color="#2C3E50")
    
    # Deterministic Safety & Injection Gate
    ax.add_patch(FancyBboxPatch((24, 65), 22, 25, boxstyle="round,pad=0.3",
                                facecolor="#FDEDEC", edgecolor="#C0392B", linewidth=1.5))
    ax.text(35, 85, "1. Intent & Safety Gate", ha="center", va="center", fontweight="bold", fontsize=10, color="#78281F")
    ax.text(35, 75, "• Legal advice filter\n• Prompt override guard\n• Regex rule interception", ha="center", va="center", fontsize=8.5, color="#2C3E50")

    # Safety Refusal Outlets
    ax.add_patch(FancyBboxPatch((24, 34), 22, 22, boxstyle="round,pad=0.3",
                                facecolor="#FADBD8", edgecolor="#922B21", linewidth=1.2, linestyle="--"))
    ax.text(35, 48, "Deterministic Refusal", ha="center", va="center", fontweight="bold", fontsize=9.5, color="#922B21")
    ax.text(35, 41, "Emits advice disclaimer\nor role refusal notice;\nLLM call bypassed", ha="center", va="center", fontsize=8.0, color="#641E16")

    # Lexical Retrieval & Relevance Gate
    ax.add_patch(FancyBboxPatch((50, 65), 23, 25, boxstyle="round,pad=0.3",
                                facecolor="#FEF9E7", edgecolor="#D4AC0D", linewidth=1.5))
    ax.text(61.5, 85, "2. Retrieval & Gate", ha="center", va="center", fontweight="bold", fontsize=10, color="#7D6608")
    ax.text(61.5, 75, "• BM25Okapi ranking\n• 18-class intent bonus\n• S_rel < 0.08 gate", ha="center", va="center", fontsize=8.5, color="#2C3E50")

    # Grounded Abstention Outlet
    ax.add_patch(FancyBboxPatch((50, 34), 23, 22, boxstyle="round,pad=0.3",
                                facecolor="#FCF3CF", edgecolor="#B7950B", linewidth=1.2, linestyle="--"))
    ax.text(61.5, 48, "Grounded Abstention", ha="center", va="center", fontweight="bold", fontsize=9.5, color="#7D6608")
    ax.text(61.5, 41, "\"The contract does not\nsay...\"; zero hallucination;\nno compute consumed", ha="center", va="center", fontsize=8.0, color="#7D6608")

    # Sanitization & Model Generation
    ax.add_patch(FancyBboxPatch((77, 65), 21, 25, boxstyle="round,pad=0.3",
                                facecolor="#E8F8F5", edgecolor="#16A085", linewidth=1.5))
    ax.text(87.5, 85, "3. Context Sanitizer", ha="center", va="center", fontweight="bold", fontsize=10, color="#0E6251")
    ax.text(87.5, 75, "• Excludes hidden text\n• PII masked (Verhoeff)\n• XML untrusted context\n• Controlled LLM call", ha="center", va="center", fontsize=8.2, color="#2C3E50")

    # Dual-Layer Quotation Verifier (Bottom Full Width)
    ax.add_patch(FancyBboxPatch((2, 4), 96, 23, boxstyle="round,pad=0.3",
                                facecolor="#EAECEE", edgecolor="#2C3E50", linewidth=1.5))
    ax.text(50, 21.5, "4. Post-Generation Grounding & Citation Verifier (Unicode NFKC)", ha="center", va="center", fontweight="bold", fontsize=10.5, color="#1A252F")
    
    v_boxes = [
        ("Verbatim Ellipsis Matching", "Quotes >= 4 words checked in\nexact source sequential order", 5, 7),
        ("Negation Shift Verification", "Rejects quotes if omitted text\ncontains dropped negations", 37, 7),
        ("Citation Resolution & Banner", "Emits interactive verified chips\nor triggers amber warning banner", 69, 7)
    ]
    for title, desc, x_pos, y_pos in v_boxes:
        ax.add_patch(FancyBboxPatch((x_pos, y_pos), 27, 11, boxstyle="round,pad=0.2",
                                    facecolor="#FFFFFF", edgecolor="#7F8C8D", linewidth=1.0))
        ax.text(x_pos + 13.5, y_pos + 7.5, title, ha="center", va="center", fontweight="bold", fontsize=8.5, color="#2C3E50")
        ax.text(x_pos + 13.5, y_pos + 3.5, desc, ha="center", va="center", fontsize=7.6, color="#566573")

    # Arrows
    arr = dict(facecolor='#2C3E50', edgecolor='#1A252F', arrowstyle='->', lw=1.5)
    ax.annotate('', xy=(24, 77.5), xytext=(20, 77.5), arrowprops=arr)
    ax.annotate('', xy=(50, 77.5), xytext=(46, 77.5), arrowprops=arr)
    ax.annotate('', xy=(77, 77.5), xytext=(73, 77.5), arrowprops=arr)
    ax.annotate('', xy=(87.5, 27), xytext=(87.5, 65), arrowprops=arr)
    
    # Downward branching arrows
    ax.annotate('Refusal', xy=(35, 56), xytext=(35, 65), arrowprops=dict(facecolor='#C0392B', edgecolor='#922B21', arrowstyle='->', lw=1.2))
    ax.annotate('S_rel < 0.08', xy=(61.5, 56), xytext=(61.5, 65), arrowprops=dict(facecolor='#D4AC0D', edgecolor='#B7950B', arrowstyle='->', lw=1.2))

    plt.tight_layout()
    fig.savefig('paper/figures/fig3_grounding_flow.pdf')
    fig.savefig('paper/figures/fig3_grounding_flow.png')
    plt.close()
    print("Generated Fig 3: Grounding Flow")

# ==============================================================================
# FIG 4: ENLARGED THREAT MODEL & DEFENSE BOUNDARIES
# ==============================================================================
def draw_fig4_threat_model():
    fig, ax = plt.subplots(figsize=(6.8, 8.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')
    
    # 1. Untrusted Perimeter (Top)
    ax.add_patch(FancyBboxPatch((3, 72), 94, 25, boxstyle="round,pad=0.3",
                                facecolor="#FDEDEC", edgecolor="#E74C3C", linewidth=1.5))
    ax.text(50, 93.5, "UNTRUSTED EXTERNAL PERIMETER", ha="center", va="center", fontweight="bold", color="#78281F", fontsize=11)
    
    ax.text(5, 87, "• Threat 1: Adversarial PDF Binaries", fontweight="bold", color="#922B21", fontsize=9.2)
    ax.text(7, 83.5, "Incremental revision overwrites, AcroForm field fraud, white-on-white text layers, microfonts.", fontsize=8.0, color="#2C3E50")
    
    ax.text(5, 78.5, "• Threat 2: Hostile Natural Language Queries", fontweight="bold", color="#922B21", fontsize=9.2)
    ax.text(7, 75.0, "Indirect prompt injections, legal advice traps, cross-tenant ID enumeration queries.", fontsize=8.0, color="#2C3E50")

    # 2. Defensive Verification Barriers (Middle)
    ax.add_patch(FancyBboxPatch((3, 37), 94, 30, boxstyle="round,pad=0.3",
                                facecolor="#FEF9E7", edgecolor="#F1C40F", linewidth=1.5))
    ax.text(50, 63.5, "MULTI-TIER DEFENSE & SANITIZATION BARRIER", ha="center", va="center", fontweight="bold", color="#7D6608", fontsize=11)
    
    def_points = [
        ("Perimeter Isolation", "Content-addressed storage, temporary atomic staging, rate limiting (20/min), strict 404s."),
        ("Forensic Filtering", "Dynamic WCAG contrast calculation (<1.5:1), quarantine of hidden text from LLM prompts."),
        ("Data Sanitization", "Algorithmic PII masking via Verhoeff (Aadhaar) and Luhn (Cards); XML boundary escaping."),
        ("Deterministic Gates", "Pre-model advice regex interceptor & relative relevance gate (S_rel < 0.08 abstention).")
    ]
    for idx, (title, desc) in enumerate(def_points):
        ax.text(5, 57.5 - idx*5.6, f"• {title}:", fontweight="bold", color="#B7950B", fontsize=8.8)
        ax.text(7, 54.2 - idx*5.6, desc, fontsize=8.0, color="#2C3E50")

    # 3. Trusted Enterprise Perimeter (Bottom)
    ax.add_patch(FancyBboxPatch((3, 4), 94, 28, boxstyle="round,pad=0.3",
                                facecolor="#E8F8F5", edgecolor="#2ECC71", linewidth=1.5))
    ax.text(50, 28.5, "TRUSTED ENTERPRISE CORE & PERSISTENCE", ha="center", va="center", fontweight="bold", color="#0E6251", fontsize=11)
    
    trust_points = [
        ("Isolated PostgreSQL Multi-Tenancy", "Strict tenant queries (user_id == current_user.id), reference-counted physical file unlinking."),
        ("Cryptographic Session Store", "Server-side 32-byte secure session tokens, SHA-256 database hashing, double-submit CSRF."),
        ("Post-Generation Grounding Guard", "NFKC Unicode canonicalization, verbatim sequential quote checking, negation omission screening.")
    ]
    for idx, (title, desc) in enumerate(trust_points):
        ax.text(5, 23.0 - idx*6.8, f"• {title}:", fontweight="bold", color="#117A65", fontsize=8.8)
        ax.text(7, 19.5 - idx*6.8, desc, fontsize=8.0, color="#2C3E50")

    # Inter-layer arrows
    arr = dict(facecolor='#34495E', edgecolor='#2C3E50', arrowstyle='->', lw=1.8)
    ax.annotate('', xy=(50, 67), xytext=(50, 72), arrowprops=arr)
    ax.annotate('', xy=(50, 32), xytext=(50, 37), arrowprops=arr)

    plt.tight_layout()
    fig.savefig('paper/figures/fig4_threat_model.pdf')
    fig.savefig('paper/figures/fig4_threat_model.png')
    plt.close()
    print("Generated Fig 4: Threat Model")

if __name__ == '__main__':
    draw_fig1_architecture()
    draw_fig2_pipeline()
    draw_fig3_grounding_flow()
    draw_fig4_threat_model()

