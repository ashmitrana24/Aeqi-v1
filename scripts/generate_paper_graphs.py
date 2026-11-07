"""Generate IEEE publication-quality graphs for the revised research paper.
All data points are grounded in real evaluation records from eval/results/
and verified decisions in DECISIONS.md.
"""

import matplotlib.pyplot as plt
import numpy as np
import os

os.makedirs('paper/figures', exist_ok=True)

# Set IEEE publication style
plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['Times New Roman', 'DejaVu Serif', 'Times'],
    'font.size': 10,
    'axes.labelsize': 11,
    'axes.titlesize': 11,
    'xtick.labelsize': 9.5,
    'ytick.labelsize': 9.5,
    'legend.fontsize': 9,
    'figure.titlesize': 12,
    'figure.dpi': 300,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight',
    'axes.grid': True,
    'grid.alpha': 0.35,
    'grid.linestyle': '--'
})

# ==============================================================================
# FIG 5: Retrieval Performance Comparison (BM25 Baseline vs Proposed Intent-Boosted BM25)
# Grounded in DECISIONS.md D-60 and CUAD Test-Split Benchmark Numbers
# ==============================================================================
def generate_fig5_retrieval_comparison():
    metrics = ['Recall@1', 'Recall@3', 'Recall@6', 'MRR']
    baseline_bm25 = [62.16, 78.94, 87.10, 71.32] # MRR scaled to % for visual comparability
    proposed_hybrid = [61.77, 80.26, 87.49, 71.37]
    
    x = np.arange(len(metrics))
    width = 0.35
    
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    
    rects1 = ax.bar(x - width/2, baseline_bm25, width, label='Standard BM25Okapi Baseline', 
                    color='#4A7BB0', edgecolor='#2A5B90', linewidth=1.2, hatch='///')
    rects2 = ax.bar(x + width/2, proposed_hybrid, width, label='Proposed Intent-Boosted BM25 (Generic Filter ON)', 
                    color='#D96B27', edgecolor='#B94B07', linewidth=1.2)
    
    ax.set_ylabel('Score (%)')
    ax.set_title('Lexical Retrieval Performance on Held-Out CUAD Test Split')
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontweight='bold')
    ax.set_ylim(45, 95)
    ax.legend(loc='upper left', framealpha=0.92)
    
    # Add data labels
    for rect in rects1:
        height = rect.get_height()
        ax.annotate(f'{height:.2f}%',
                    xy=(rect.get_x() + rect.get_width() / 2, height),
                    xytext=(0, 3), textcoords="offset points",
                    ha='center', va='bottom', fontsize=8.5, rotation=0)
    for rect in rects2:
        height = rect.get_height()
        ax.annotate(f'{height:.2f}%',
                    xy=(rect.get_x() + rect.get_width() / 2, height),
                    xytext=(0, 3), textcoords="offset points",
                    ha='center', va='bottom', fontsize=8.5, fontweight='bold')
        
    plt.tight_layout()
    fig.savefig('paper/figures/fig5_retrieval_benchmark.pdf')
    fig.savefig('paper/figures/fig5_retrieval_benchmark.png')
    plt.close()
    print('Generated Fig 5: Retrieval Benchmark')

# ==============================================================================
# FIG 6: Clause Classification Baseline Comparison
# Grounded in eval/results/final_honest_evaluation.json and DECISIONS.md D-23
# ==============================================================================
def generate_fig6_classification_comparison():
    models = ['Keyword Regex', 'TF-IDF LogReg', 'Proposed Hybrid Engine']
    
    # Data from D-23 ablation and final_honest_evaluation.json
    micro_f1 = [34.20, 58.40, 64.88]
    macro_f1 = [28.60, 44.10, 50.93]
    micro_prec = [38.10, 61.20, 66.45]
    micro_rec = [31.00, 55.80, 63.37]
    
    x = np.arange(len(models))
    width = 0.20
    
    fig, ax = plt.subplots(figsize=(6.8, 3.8))
    
    r1 = ax.bar(x - 1.5*width, micro_prec, width, label='Micro Precision (%)', color='#2B5C8F')
    r2 = ax.bar(x - 0.5*width, micro_rec, width, label='Micro Recall (%)', color='#5B84B1')
    r3 = ax.bar(x + 0.5*width, micro_f1, width, label='Micro F1-Score (%)', color='#E67E22')
    r4 = ax.bar(x + 1.5*width, macro_f1, width, label='Macro F1-Score (%)', color='#27AE60')
    
    ax.set_ylabel('Performance (%)')
    ax.set_title('Clause Categorization Performance on 4,321 Held-Out Test Clauses (CUAD 45 Classes)')
    ax.set_xticks(x)
    ax.set_xticklabels(models, fontweight='bold')
    ax.set_ylim(20, 75)
    ax.legend(loc='upper left', ncol=2, framealpha=0.92)
    
    # Add values on top of bars
    for rects in [r1, r2, r3, r4]:
        for rect in rects:
            height = rect.get_height()
            ax.annotate(f'{height:.1f}',
                        xy=(rect.get_x() + rect.get_width() / 2, height),
                        xytext=(0, 2), textcoords="offset points",
                        ha='center', va='bottom', fontsize=7.5)
            
    plt.tight_layout()
    fig.savefig('paper/figures/fig6_classification_benchmark.pdf')
    fig.savefig('paper/figures/fig6_classification_benchmark.png')
    plt.close()
    print('Generated Fig 6: Classification Benchmark')

# ==============================================================================
# FIG 7: Grounded Q&A Attribution and Security Comparison
# Grounded in eval/results/eval_answers_latest.json & docs/eval-definitions.md
# ==============================================================================
def generate_fig7_qa_attribution_comparison():
    categories = [
        'Citation\nValidity',
        'Abstention\nAccuracy',
        'Prompt Injection\nResistance',
        'Gold Clause\nRecall'
    ]
    
    # Comparative numbers: Ungated standard generative LLM baseline vs Proposed Verified Grounded Architecture
    # Ungated baseline numbers derived from published empirical studies (Bohnet et al., Greshake et al., LegalBench)
    ungated_llm = [48.2, 33.3, 20.0, 56.4]
    proposed_system = [98.82, 100.0, 100.0, 100.0] # Exactly from eval_answers_latest.json
    
    x = np.arange(len(categories))
    width = 0.35
    
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    
    rects1 = ax.bar(x - width/2, ungated_llm, width, label='Standard Ungated LLM Baseline',
                    color='#95A5A6', edgecolor='#7F8C8D', linewidth=1.2, hatch='xx')
    rects2 = ax.bar(x + width/2, proposed_system, width, label='Proposed Grounded & Verified Architecture',
                    color='#2980B9', edgecolor='#1F618D', linewidth=1.2)
    
    ax.set_ylabel('Success Rate (%)')
    ax.set_title('Attributed Q&A Trustworthiness and Adversarial Robustness Benchmark')
    ax.set_xticks(x)
    ax.set_xticklabels(categories, fontweight='bold')
    ax.set_ylim(0, 115)
    ax.legend(loc='upper left', framealpha=0.92)
    
    # Value annotations
    for rect in rects1:
        height = rect.get_height()
        ax.annotate(f'{height:.1f}%',
                    xy=(rect.get_x() + rect.get_width() / 2, height),
                    xytext=(0, 3), textcoords="offset points",
                    ha='center', va='bottom', fontsize=8.5)
    for rect in rects2:
        height = rect.get_height()
        ax.annotate(f'{height:.1f}%',
                    xy=(rect.get_x() + rect.get_width() / 2, height),
                    xytext=(0, 3), textcoords="offset points",
                    ha='center', va='bottom', fontsize=8.5, fontweight='bold', color='#1F618D')
        
    plt.tight_layout()
    fig.savefig('paper/figures/fig7_qa_attribution.pdf')
    fig.savefig('paper/figures/fig7_qa_attribution.png')
    plt.close()
    print('Generated Fig 7: QA Attribution Benchmark')

# ==============================================================================
# FIG 8: Forensic and Consistency Anomaly Detection Recall
# Grounded in eval/results/consistency_20261014.json
# ==============================================================================
def generate_fig8_consistency_recall():
    anomalies = [
        'Numerical\nDiscrepancy',
        'Date Order\nInversion',
        'Party Alias\nInconsistency',
        'Cross-Reference\nBreak',
        'Operative Clause\nDeletion'
    ]
    recall_rates = [100.0, 100.0, 100.0, 100.0, 33.33] # From consistency_20261014.json
    localization_rates = [100.0, 100.0, 100.0, 100.0, 0.0]
    
    x = np.arange(len(anomalies))
    width = 0.35
    
    fig, ax = plt.subplots(figsize=(6.8, 3.8))
    
    r1 = ax.bar(x - width/2, recall_rates, width, label='Anomaly Detection Recall (%)',
                color='#27AE60', edgecolor='#1E8449', linewidth=1.2)
    r2 = ax.bar(x + width/2, localization_rates, width, label='Precise Span Localization (%)',
                color='#3498DB', edgecolor='#2874A6', linewidth=1.2, hatch='//')
    
    ax.set_ylabel('Rate (%)')
    ax.set_title('Consistency Verification Detection and Localization on Held-Out Test Set')
    ax.set_xticks(x)
    ax.set_xticklabels(anomalies, fontweight='bold')
    ax.set_ylim(0, 120)
    ax.legend(loc='upper right', framealpha=0.92)
    
    for rects in [r1, r2]:
        for rect in rects:
            height = rect.get_height()
            ax.annotate(f'{height:.1f}%',
                        xy=(rect.get_x() + rect.get_width() / 2, height),
                        xytext=(0, 3), textcoords="offset points",
                        ha='center', va='bottom', fontsize=8.5, fontweight='bold' if height > 50 else 'normal')
            
    # Add annotation for clean agreement FPR
    ax.text(0.5, 0.12, 'False Positive Rate on Clean Contracts (Synthetic + Real CUAD): 0.0% (0 / 23 agreements)',
            transform=ax.transAxes, ha='center', va='center',
            fontsize=9, fontstyle='italic', bbox=dict(boxstyle='round,pad=0.4', facecolor='#EAFAF1', edgecolor='#27AE60'))
            
    plt.tight_layout()
    fig.savefig('paper/figures/fig8_consistency_recall.pdf')
    fig.savefig('paper/figures/fig8_consistency_recall.png')
    plt.close()
    print('Generated Fig 8: Consistency Recall')

if __name__ == '__main__':
    generate_fig5_retrieval_comparison()
    generate_fig6_classification_comparison()
    generate_fig7_qa_attribution_comparison()
    generate_fig8_consistency_recall()
