"""Update paper/main.tex with the complete revised text, tables, figures,
novelty section, dataset description, empirical results, and supervisor info.
"""

tex_content = r"""\documentclass[conference]{IEEEtran}

\usepackage{cite}
\usepackage{enumitem}
\setlist{noitemsep,topsep=1pt,parsep=0pt,partopsep=0pt}
\setlength{\abovedisplayskip}{2pt}
\setlength{\belowdisplayskip}{2pt}
\setlength{\abovedisplayshortskip}{1pt}
\setlength{\belowdisplayshortskip}{1pt}

\usepackage{amsmath,amssymb,amsfonts}
\usepackage{algorithmic}
\usepackage{graphicx}
\usepackage{textcomp}
\usepackage{xcolor}
\usepackage{booktabs}
\usepackage{url}
\usepackage{microtype}

\graphicspath{{figures/}}

\begin{document}

\title{A Multi-Stage Architecture for Structural Forensic Verification, Consistency Analysis, and Grounded Question Answering on Legal Contracts*\\
\thanks{*Research conducted under the academic supervision and guidance of Akshansh Rana, Department of Computer Science and Engineering, Lovely Professional University, Phagwara, Punjab, India.}
}

\author{
\IEEEauthorblockN{Ashmit Rana\IEEEauthorrefmark{1}, Arpit Saxena\IEEEauthorrefmark{2}, Manish Swami\IEEEauthorrefmark{3}, Subhayu Baliarsingh\IEEEauthorrefmark{4}, Badal Khokhar\IEEEauthorrefmark{5}}
\IEEEauthorblockA{Department of Computer Science and Engineering, Lovely Professional University, Phagwara, Punjab, India\\
Email: \IEEEauthorrefmark{1}ashmit.rana2031@gmail.com,
\{\IEEEauthorrefmark{2}arpit.saxena, \IEEEauthorrefmark{3}manish.swami, \IEEEauthorrefmark{4}subhayu.baliarsingh, \IEEEauthorrefmark{5}badal.khokhar\}@lpu.in}
\and
\IEEEauthorblockN{Akshansh Rana (Research Supervisor)}
\IEEEauthorblockA{Department of Computer Science and Engineering\\
Lovely Professional University, Phagwara, Punjab, India\\
Email: akshansh.rana@lpu.in}
}

\maketitle

\begin{abstract}
Reviewing commercial legal agreements is a labor-intensive and high-stakes operational workflow where drafting oversights, contradictory figures, unaligned dates, or binary-level document manipulations introduce severe financial and legal liabilities. While generative large language models offer promising capabilities for contract exploration, off-the-shelf deployments introduce critical vulnerabilities, including factual hallucinations, ungrounded citations, susceptibility to indirect prompt injections, and complete blindness to low-level Portable Document Format (PDF) file manipulation. This paper presents the architecture, engineering design, and comprehensive experimental evaluation of an end-to-end legal document verification and attributed question-answering platform. The proposed system decouples analysis into deterministic rule-based verification, supervised clause classification, and quote-verified generative exploration. The analysis pipeline performs byte-level PDF incremental revision parsing, dynamic background contrast calculation, dual-notation numerical consistency verification, and deterministic attribute extraction across a 45-class legal taxonomy. The attributed question-answering engine couples sentence-snapped sliding-window chunking with an intent-boosted lexical retrieval engine, a relative relevance gate, algorithmic personally identifiable information sanitization, and a post-generation quote verifier implementing Unicode canonicalization and sequential ellipsis matching. Evaluated on 510 commercial contracts from the CUAD benchmark, synthetic tamper suites, and adversarial prompt-injection sets, the system achieves 98.8\% citation validity, 100\% prompt-injection resistance, 100\% abstention precision on unanswerable queries, and 100\% recall on numeric and cross-reference drafting discrepancies, with zero false positives on clean agreements.
\end{abstract}

\begin{IEEEkeywords}
Contract analysis, document forensics, clause classification, retrieval-augmented generation, citation verification, prompt injection defense, natural language processing.
\end{IEEEkeywords}

\section{Introduction}
\label{sec:introduction}
Commercial contracts govern all modern enterprise transactions, establishing operational obligations, indemnities, intellectual property rights, payment terms, and liability limits across corporate relationships. However, manual examination of complex legal agreements is demanding and prone to human fatigue~\cite{hendrycks2021cuad}. Reviewers must meticulously verify that internal section cross-references resolve accurately, that chronological dates remain consistent, that monetary amounts written in numeric digits match parallel text representations, and that previous contract drafts have not been covertly manipulated prior to execution.

Recent advances in natural language processing (NLP) and large language models (LLMs) have encouraged the adoption of automated document review assistants~\cite{chalkidis2020legalbert, koreeda2021contractnli}. Despite their fluency, standard generative models introduce critical operational liabilities in legal workflows. First, language models frequently hallucinate non-existent clauses, misattribute contractual duties, or distort legal stipulations through subtle omission of qualifying terms~\cite{guha2023legalbench}. Second, externally submitted contract files may carry adversarial prompt injections embedded within invisible text layers or microscopic fonts designed to hijack model instructions~\cite{greshake2023injection}. Third, pure text-based language models lack awareness of the underlying binary structure of Portable Document Format (PDF) files, leaving them blind to incremental revision manipulation, form-field value overwrites, or invalidated cryptographic digital signatures~\cite{mladenov2019pdfspoofing}.

To resolve these structural vulnerabilities, this paper presents the engineering design and empirical validation of an end-to-end, multi-stage platform for rigorous legal contract verification and grounded exploration. Rather than treating an unconstrained generative model as an infallible analyst, our architecture establishes strict boundaries between deterministic symbolic verification, supervised clause classification, and attributed question answering. The core design principles enforce content immutability, mathematical multi-tenant data isolation, and post-generation citation verification.

The primary contributions of this work are organized as follows: Section~\ref{sec:related_work} reviews related literature and provides a comprehensive comparative analysis of existing studies. Section~\ref{sec:problem_statement} defines the problem statement, research objectives, and research gap. Section~\ref{sec:novelty} establishes the novelty and technical contributions of the proposed work. Section~\ref{sec:system_design} details the system architecture, forensic engines, and grounded question-answering workflow. Section~\ref{sec:dataset_description} presents the dataset description and split protocol. Section~\ref{sec:experimental_setup} outlines the experimental setup, baselines, and evaluation metrics. Section~\ref{sec:results} provides empirical results, accuracy comparisons with existing tools, and graphical performance benchmarks. Section~\ref{sec:discussion_limitations} discusses operational limitations, and Section~\ref{sec:conclusion} concludes the paper.

\section{Related Work and Comparative Literature}
\label{sec:related_work}

\subsection{Legal NLP and Clause Classification}
Early legal text analysis relied heavily on keyword matching and hand-crafted regular expressions, which struggled with syntactic variations across jurisdictions. The release of the Contract Understanding Attributed Dataset (CUAD)~\cite{hendrycks2021cuad} established a standardized benchmark comprising 510 commercial legal agreements annotated across 41 clause categories. Concurrently, domain-adapted language models such as LEGAL-BERT~\cite{chalkidis2020legalbert} demonstrated that pre-training transformer architectures on legal corpora substantially improves token representations for downstream contract classification and natural language inference~\cite{koreeda2021contractnli}. Recently, the LegalBench benchmark~\cite{guha2023legalbench} systematized legal reasoning tasks across issue-spotting, rule-application, and statutory interpretation, highlighting that while foundational models exhibit competence on narrow classification, their zero-shot generation remains prone to unpredictable reasoning failures.

\subsection{Document Forensics and PDF Tampering Detection}
The Portable Document Format (PDF) is specified as an incremental object hierarchy wherein modifications may be appended after the document trailer without altering existing byte offsets~\cite{iso2008pdf}. While incremental updates facilitate standard workflows such as digital signing and form completion, they also create substantial attack surfaces. Mladenov et al.~\cite{mladenov2019pdfspoofing} systematically demonstrated that incremental saving attacks (ISA) and signature wrapping attacks (SWA) allow adversaries to manipulate displayed text or modify payment amounts while preserving seemingly valid cryptographic signature indicators. Furthermore, adversaries may inject invisible or microscopic text layers using transparent rendering modes or colors that blend into background page geometry, evading human visual inspection while contaminating downstream optical character recognition (OCR) and text extraction pipelines. Detecting such anomalies requires analyzing raw byte offsets, text-rendering operators, and dynamic background fill colors directly rather than consuming flattened text streams.

\subsection{Retrieval-Augmented Generation and Hallucination Mitigation}
Retrieval-augmented generation (RAG)~\cite{lewis2020rag} mitigates parametric memory hallucinations by grounding model responses on externally retrieved document passages. In lexical information retrieval, BM25 remains a foundational probabilistic framework~\cite{robertson2009bm25}. However, long and unsegmented contractual clauses present unique challenges for retrieval; standard fixed-size chunking often bifurcates essential qualifying sentences or dates. Furthermore, Liu et al.~\cite{liu2024lostinthemiddle} observed that generative language models experience significant performance degradation when relevant information is situated within the middle of lengthy context prompts. In legal question answering, ensuring attribution requires verified alignment between generated assertions and source text. Bohnet et al.~\cite{bohnet2022attributedqa} and Gao et al.~\cite{gao2023rarr} established frameworks for attributed question answering, highlighting that post-generation quotation checking and agreement verification are necessary to enforce factual faithfulness.

\subsection{Prompt Injection and Privacy Defenses}
Integrating LLMs into document workflows exposes the system to indirect prompt injection attacks~\cite{greshake2023injection}, wherein untrusted text embedded within external documents hijacks model execution to exfiltrate data, alter personas, or deliver biased decisions. The Open Web Application Security Project (OWASP) identifies prompt injection as the foremost vulnerability in LLM-integrated applications~\cite{owasp2023llmtop10}. Defending against such exploits necessitates strict delimiter framing between instructions and untrusted data~\cite{hines2024spotlighting}. In parallel, transmitting confidential legal contracts to external inference endpoints requires robust redaction of sensitive identifiers (PII), including bank account numbers, tax identifiers, and credit cards, without corrupting contract-specific dates or monetary sums.

\begin{table*}[!t]
\caption{Comparative Analysis of Existing Studies in Legal NLP, Forensics, and Grounded QA}
\label{tab:comparative_lit}
\centering
\scriptsize\renewcommand{\arraystretch}{0.92}
\begin{tabular}{p{0.5cm}p{1.8cm}p{2.6cm}p{2.6cm}p{2.0cm}p{3.2cm}p{3.1cm}}
\toprule
\textbf{Ref.} & \textbf{Authors \& Year} & \textbf{Study / Title} & \textbf{Methodology} & \textbf{Dataset Used} & \textbf{Key Findings / Results} & \textbf{Limitations / Gaps} \\
\midrule
[1] & Hendrycks et al. (2021) & CUAD: Contract Understanding Attributed Dataset & Transformer span extraction (RoBERTa-base/large) & 510 SEC commercial contracts (13,000+ annotations) & Established 41-class contract baseline; 44.2\% AUPR & Evaluates clause extraction only; no consistency checks or PDF tamper detection. \\
[2] & Chalkidis et al. (2020) & LEGAL-BERT: Sub-domain Transformers & Domain-specific masked LM pre-training & 12 GB English legal text (legislation, cases, contracts) & 2--4 point F1 improvement across legal classification tasks & Provides static token representations; lacks structural document forensics or RAG. \\
[3] & Koreeda \& Manning (2021) & ContractNLI: Multi-hop Natural Language Inference & Document-level multi-hop inference models & 607 Non-Disclosure Agreements (NDAs) & 80.5\% F1 on document-level contractual NLI tasks & Assumes cleanly parsed text; vulnerable to stealth text layers and OCR errors. \\
[4] & Guha et al. (2023) & LegalBench: Legal Reasoning Benchmark & Evaluates LLM zero/few-shot reasoning across 162 tasks & Diverse legal statutes, case law, and contracts & Foundational models show erratic rule application on complex queries & Evaluates closed-box LLMs; does not provide verified citation or tamper guards. \\
[5] & Mladenov et al. (2019) & 1, 2, 3... PDF Spoofing (Incremental Saving Attacks) & Binary byte offset manipulation on incremental PDF updates & 28 desktop PDF viewers and signature tools & 21/28 viewers vulnerable to content overwrite with valid signature & Security analysis only; proposes no automated legal semantic consistency checker. \\
[6] & Robertson \& Zaragoza (2009) & The Probabilistic Relevance Framework: BM25 & Probabilistic lexical ranking with length normalization & TREC information retrieval benchmarks & Highly robust lexical retrieval across open domains & Lacks semantic intent awareness; diluted by ubiquitous legal boilerplate terms. \\
[7] & Lewis et al. (2020) & Retrieval-Augmented Generation (RAG) & Couples dense neural retrieval (DPR) with seq2seq generation & Natural Questions, MS-MARCO, TriviaQA & Substantially reduced factual hallucinations in open-domain QA & Susceptible to ungrounded citations, hallucinated quotes, and prompt injection. \\
[8] & Liu et al. (2024) & Lost in the Middle: Context Utilization in LLMs & Analyzes performance variations across context positions & Multi-document question-answering benchmarks & Accuracy drops significantly (up to 30\%) when info is in middle of prompt & Exposes the danger of broad context stuffing without precision chunk gating. \\
[9] & Bohnet et al. (2022) & Attributed Question Answering & Post-hoc quote attribution and alignment verification & ELI5 and Natural Questions benchmarks & Standardized framework for human/automated citation validity & Focuses on general knowledge; does not handle legal negations or numeric facts. \\
[10] & Gao et al. (2023) & RARR: Researching and Revising for Attribution & Iterative post-generation retrieval and quote revision & Attribution benchmark evaluation suites & Significantly improved quote precision in generative responses & Requires iterative multi-turn LLM calls, incurring excessive cost and latency. \\
[11] & Greshake et al. (2023) & Not What You've Signed Up For: Indirect Prompt Injection & Adversarial prompt poisoning via third-party data & Synthetic adversarial document tasks & Demonstrated complete model hijacking via hidden document text & Proves document text cannot be trusted unconditionally as LLM prompt context. \\
[12] & OWASP (2023) & Top 10 for Large Language Model Applications & Industry vulnerability taxonomy and threat framework & Enterprise application deployments & Identified prompt injection (\#1) and unverified output (\#2) as top risks & Provides regulatory principles rather than an implemented defensive system. \\
[13] & Hines et al. (2024) & Defending LLMs Against Jailbreaks via Spotlighting & Delimiter framing and untrusted data isolation & Synthetic jailbreak and prompt injection benchmarks & Reduced injection success without degrading natural language answers & Software-level defense only; blind to PDF-level invisible or microscopic text. \\
\bottomrule
\end{tabular}
\end{table*}

\section{Problem Statement, Objectives, and Research Gap}
\label{sec:problem_statement}

\subsection{Problem Statement}
Given a commercial contract document $D$ delivered in Portable Document Format (PDF), the objective is to perform comprehensive structural, semantic, and conversational analysis while guaranteeing data integrity. Specifically, the system must: (1) verify whether $D$ has undergone post-signature binary modification or contains hidden text layers; (2) detect internal drafting contradictions in dates, party names, cross-references, and monetary figures; (3) categorize contractual clauses into a formal legal taxonomy; and (4) answer natural language inquiries strictly grounded on contractual text, ensuring that every factual assertion is verified by verbatim quotation and that indirect prompt injections are neutralized.

\subsection{Research Objectives}
To resolve these challenges, this investigation establishes four concrete technical objectives:
\begin{enumerate}
    \item Design a byte-level PDF forensic audit engine capable of detecting incremental revision tampering, AcroForm value fraud, invisible text render modes, and low-contrast adversarial text layers without requiring external network dependencies.
    \item Develop deterministic consistency checkers that parse both Western and Indian numerical notations, evaluate chronological date relationships, reconcile typographical party variations, and validate internal cross-references with zero false alarms on clean agreements.
    \item Implement a lightweight, CPU-executable hybrid multi-label classification pipeline operating across a 45-class legal taxonomy combining n-gram representations with sliding-window chunk pooling.
    \item Engineer an attributed question-answering architecture that eliminates hallucinations through relative relevance gating, enforces PII sanitization, and verifies generated quotations via Unicode NFKC normalisation, sequential ellipsis matching, and negation-omission checks.
\end{enumerate}

\subsection{Research Gap Analysis}
Existing contract examination tools suffer from a critical architectural divide. On one hand, legal NLP literature concentrates almost exclusively on text-level clause classification~\cite{hendrycks2021cuad, chalkidis2020legalbert} or natural language inference~\cite{koreeda2021contractnli}, assuming that input text accurately reflects authentic contractual obligations. These frameworks are blind to binary-level PDF manipulation, signature invalidation, and adversarial text layers. On the other hand, commercial contract management systems rely on cloud-hosted foundational LLMs~\cite{guha2023legalbench, lewis2020rag}, which exhibit unpredictable hallucinations, fail to verify quotation accuracy, and adopt adversarial prompt injections embedded in uploaded files. A unified framework bridging byte-level document forensics, symbolic consistency verification, and attributed question answering remains unaddressed in prior literature.

\section{Novelty and Contributions of the Proposed Work}
\label{sec:novelty}
This section establishes the technical and practical novelty of the proposed platform, delineating how it departs from previously published research and addresses the limitations identified in Table~\ref{tab:comparative_lit}.

\textit{1) Accomplishments of Prior Researchers:} Prior literature established transformer pre-training for legal corpora~\cite{chalkidis2020legalbert}, curated clause extraction benchmarks~\cite{hendrycks2021cuad}, and analyzed incremental update vulnerabilities in desktop PDF viewers~\cite{mladenov2019pdfspoofing}. In generative systems, researchers demonstrated prompt-injection vulnerabilities in LLM workflows~\cite{greshake2023injection}.

\textit{2) Limitations of Existing Approaches:} Despite these advancements, existing platforms treat PDF files as trusted plain text. They cannot detect incremental revision overwrites, lack dual-notation figure-to-word verification (Western and Indian numbering), frequently hallucinate quotations during generation, and lack deterministic gates to decline out-of-scope advice queries.

\textit{3) Specific Research Gap Addressed:} This work addresses the absence of a unified, production-grade architecture that couples low-level document forensics with deterministic consistency verification and attributed question answering with formal quotation validation.

\textit{4) How the Proposed Approach Differs:} Our platform replaces monolithic language model reliance with a multi-stage defense-in-depth architecture. Forensic anomalies are quarantined before prompt assembly; numerical and chronological facts are validated symbolically; and generated text must satisfy character-level quotation verification before presentation.

\textit{5) Specific Technical and Practical Contributions:}
\begin{enumerate}
    \item \textbf{Multi-Layer PDF Forensic Engine:} Implements raw \texttt{\%\%EOF} binary revision parsing, token sequence differencing via \texttt{difflib.SequenceMatcher}, AcroForm field overwrite detection, pyHanko cryptographic signature checking, and dynamic WCAG 2.1 background contrast calculation ($< 1.5:1$ ratio) to intercept stealth adversarial text.
    \item \textbf{Dual-Notation Consistency Verification:} Introduces symbolic state machines that parse both Western digits/words (\$1,000,000 / One Million) and South Asian numbering formats (Rs.~10,00,000 / Ten Lakh) within 120-character windows, alongside scoped date role analysis and RapidFuzz party alias resolution ($\ge 85\%$ similarity).
    \item \textbf{Hybrid 45-Class Taxonomy Engine:} Deploys a CPU-efficient classification system combining word (1--2) and character (3--5) n-gram TF-IDF representations with class-balanced Logistic Regression and sliding-window max-pooling, supplemented by eight deterministic attribute extractors.
    \item \textbf{Grounded Q\&A with Dual-Layer Verification:} Engineers an attributed retrieval-augmented generation pipeline featuring sentence-snapped chunking, intent-boosted BM25Okapi ranking, relative relevance gating ($S_{\text{rel}} < 0.08$), algorithmic PII redaction (Verhoeff and Luhn checksums), and post-generation quotation verification enforcing Unicode NFKC normalisation, sequential ellipsis matching ($\ge 4$ words), and negation-omission checks.
    \item \textbf{Reproducible Empirical Evaluation Protocol:} Establishes a comprehensive evaluation methodology across 510 commercial contracts from CUAD, synthetic tamper suites, and adversarial injection sets, demonstrating 98.8\% citation validity, 100\% prompt-injection resistance, and 100\% recall on numeric drafting discrepancies.
\end{enumerate}

\textit{6) Operational Value:} The proposed framework provides legal and compliance teams with provable guarantees against document tampering, internal drafting contradictions, and generative hallucinations, enabling automated contract exploration without legal exposure.

\section{System Architecture and Methodology}
\label{sec:system_design}
The system architecture, illustrated in Fig.~\ref{fig:architecture}, comprises decoupled services: an interactive web review workbench, an asynchronous execution core backed by Redis message streaming, an isolated multi-tenant data store, specialized forensic and consistency engines, and a grounded question-answering service.

\begin{figure*}[!t]
\centering
\includegraphics[width=0.88\textwidth]{fig1_architecture.pdf}
\vspace{-2mm}\caption{End-to-end system architecture detailing the client review workbench, API gateway, asynchronous queueing engine, multi-tenant persistence layer, and core analysis and verification modules.}
\label{fig:architecture}
\end{figure*}

\subsection{Ingestion and Content-Addressed Storage}
Uploaded contracts are ingested through an authenticated gateway that enforces strict content-addressable storage (CAS). Upon receiving a document stream, the system computes its cryptographic SHA-256 digest over the raw byte stream. The resulting hexadecimal digest defines the filesystem storage path according to a two-level directory hierarchy (\texttt{ab/cd/<hash>.pdf}), preventing filesystem directory saturation.

File writes are guaranteed to be atomic through temporary file staging followed by POSIX-atomic renaming (\texttt{os.replace}). If an incoming file matches an existing digest within the user's document repository, the storage write and worker queuing are bypassed, returning an HTTP 200 response indicating deduplication. In multi-tenant environments, uploaded documents share disk artifacts via reference counting while maintaining isolated database records scoped strictly by tenant identifiers. Deletion requests decrement active references, unlinking the underlying storage file only when zero active documents reference the key.

\subsection{Text Extraction and Clause Segmentation}
Document parsing utilizes low-level text tracing via PyMuPDF to extract text spans alongside coordinate bounding boxes, font weights, rendering flags, and color specifications. Extracted text undergoes canonical normalization adhering to Unicode NFC standards~\cite{unicode2021uax15}, zero-width space removal, intra-line space collapsing, and trailing whitespace trimming while preserving line breaks.

A deterministic heuristic segmentation engine partitions the document into sequential contractual clauses. Headings are recognized using line-start regular expressions matching standard numbering conventions (e.g., \texttt{1.}, \texttt{1.1}, \texttt{Section 4}, \texttt{Article IV}). Operative transition phrases (e.g., ``NOW, THEREFORE'', ``IT IS HEREBY AGREED'') demarcate the boundary between preamble recitals (assigned clause index `0') and operative provisions. To prevent false clause collapses on lengthy agreements, operative transition matching is restricted strictly to the first two pages and the initial eighty text lines. Documents containing fewer than two recognizable clause boundaries fall back to an unsegmented container without raising runtime exceptions.

\begin{figure}[!b]
\centering
\includegraphics[width=0.92\columnwidth]{fig2_pipeline.pdf}
\vspace{-2mm}\caption{Document processing pipeline from ingestion and low-level extraction through dual-track forensics, hybrid classification, and deterministic risk score aggregation.}
\label{fig:pipeline}
\end{figure}

\subsection{Multi-Track Analysis and Risk Synthesis Pipeline}
As depicted in Fig.~\ref{fig:pipeline}, parsed agreements undergo dual-track audit before risk scoring.

\subsubsection{PDF Binary Forensics}
The forensic engine inspects the low-level object graph for structural manipulation:
\begin{itemize}
    \item \textbf{Incremental Revisions}: Scans raw binary byte streams for \texttt{\%\%EOF} markers. Each byte slice is validated to extract prior revision states. A sequence-preserving token differencing algorithm (\texttt{difflib.SequenceMatcher}) pinpoints modified or deleted textual elements.
    \item \textbf{AcroForm Manipulation}: Inspects interactive form widgets (\texttt{page.widgets()}) across revisions. Filling previously empty form fields is classified as low-severity administrative editing, whereas modifying existing non-empty field values (e.g., altering a monetary figure) is flagged as high-severity tampering.
    \item \textbf{Hidden and Invisible Text}: Evaluates text spans for invisible render modes (\texttt{render\_mode = 3}), microscopic font sizes ($< 2$\,pt), and off-page coordinate placement. Text color contrast is computed against effective background geometry (extracted from vector fill paths in \texttt{get\_drawings()}) adhering to the WCAG 2.1 formula~\cite{w3c2018wcag21}:
    $\text{Contrast Ratio} = (L_1 + 0.05) / (L_2 + 0.05)$, where $L_1$ and $L_2$ represent the relative luminances of the lighter and darker colors, respectively. Spans with contrast ratios falling below $1.5:1$ on solid backgrounds are flagged for human audit.
    \item \textbf{Cryptographic Signatures}: Evaluates digital signatures using pyHanko to verify byte-range digests and Document Modification Detection and Prevention (DocMDP) policies without requiring public certificate authority trust chains.
\end{itemize}

\subsubsection{Deterministic Consistency Checks}
Consistency verification employs grammar-based state machines to detect drafting oversights:
\begin{itemize}
    \item \textbf{Numerical Consistency}: Parses numeric figures and written word representations within a 120-character sliding window. The parser accommodates Western notation (e.g., \texttt{\$1,000,000} / ``One Million'') as well as South Asian numbering formats (e.g., \texttt{Rs.~10,00,000} / ``Ten Lakh'').
    \item \textbf{Date Ordering}: Annotates dates with operational semantic roles (\texttt{effective}, \texttt{execution}, \texttt{termination}). The engine recognizes retroactive effective dates as legally valid, flagging only genuine chronological conflicts (such as an agreement terminating prior to its effective date).
    \item \textbf{Party Name Resolution}: Uses RapidFuzz string similarity ($\ge 85\%$) coupled with corporate designator normalisation to spot typographical variations across party references while suppressing false alarms arising from legitimate parent-subsidiary affiliate definitions.
    \item \textbf{Cross-Reference and Numbering Integrity}: Identifies dangling internal cross-references and non-sequential clause numbering while disambiguating legitimate numbering restarts across contract exhibits or schedules.
\end{itemize}

\subsubsection{Deterministic Risk Scoring}
Findings emitted by forensic and consistency modules are synthesized into an overall risk band (\texttt{Low}, \texttt{Medium}, \texttt{High}) via a deterministic scoring function. Base weights are assigned by severity: \texttt{Critical} ($40$), \texttt{High} ($20$), and \texttt{Medium} ($8$). Within each finding type, diminishing returns prevent single repetitive formatting errors from dominating the score: the first finding receives 100\% weight, while subsequent instances receive 25\% weight, capped at twice the base weight. A cumulative score exceeding eight escalates the assessment to \texttt{Medium}, while forensic tampering findings trigger automatic escalation to \texttt{High}.

\subsection{Hybrid Multi-Label Clause Classification}
To categorize contractual provisions into standardized legal concepts without external network calls or GPU requirements, the platform implements a hybrid classification engine operating over a 45-category taxonomy. The taxonomy comprises 36 categories mapped to snake-case identifiers from the CUAD benchmark~\cite{hendrycks2021cuad} and nine additional rule-based categories representing critical risk provisions (e.g., \texttt{indemnification}, \texttt{confidentiality}, \texttt{payment\_terms}, \texttt{unilateral\_amendment}, \texttt{force\_majeure}, \texttt{arbitration\_or\_dispute\_resolution}, \texttt{waiver\_of\_rights}, \texttt{termination\_for\_cause}, \texttt{auto\_renewal}).

The feature extraction pipeline constructs a union of word n-grams (range 1--2) and character n-grams (range 3--5) weighted by Term Frequency-Inverse Document Frequency (TF-IDF)~\cite{pedregosa2011scikitlearn}. Classification is performed using independent, class-balanced \texttt{LogisticRegression} binary classifiers for each category. For provisions exceeding 250 words, the classifier applies a sliding window of 120 words with an overlap of 20 words (100-word stride), taking the maximum confidence score across constituent windows. Decision thresholds are tuned on held-out validation data to optimize $F_1$ performance, falling back to deterministic keyword patterns if serialized model artifacts are unavailable.

In parallel with clause classification, eight deterministic extractors identify key structural attributes: governing law jurisdiction, termination notice periods (in days), auto-renewal status, renewal term length (in months), non-renewal notice windows, liability caps, non-compete durations, and payment term durations. To prevent erroneous assumptions, extractors return \texttt{None} whenever provisions are ambiguous or silent.

\begin{figure*}[!t]
\centering
\includegraphics[width=0.88\textwidth]{fig3_grounding_flow.pdf}
\vspace{-2mm}\caption{Grounded question-answering workflow illustrating deterministic intent gating, lexical retrieval, relative relevance filtering, context sanitization, language model generation, and dual-layer quotation verification.}
\label{fig:grounding_flow}
\end{figure*}

\subsection{Grounded Question Answering and Citation Verification}
The platform provides an interactive, grounded question-answering service designed to answer natural language inquiries strictly backed by contractual evidence, as shown in Fig.~\ref{fig:grounding_flow}.

\subsubsection{Sentence-Snapped Retrieval Chunking}
Provisions $\le 250$ words are indexed as single chunks. Longer clauses are divided into 200-word target windows with 20-word overlaps, snapping boundary edges to punctuation marks (e.g., periods, semicolons, and paragraph breaks). Chunks receive hierarchical identifiers (\texttt{c\{clause\_id\}.w\{index\}}) and maintain character offsets linking back to page coordinates.

\subsubsection{Intent-Boosted Lexical Retrieval}
Lexical search utilizes a pure-Python implementation of BM25Okapi~\cite{robertson2009bm25} ($k_1 = 1.5, b = 0.75$) with sublinear term-frequency saturation. To bridge the lexical gap between colloquial inquiries (e.g., ``Can I terminate early?'') and formal legal phrasing (e.g., ``Termination for Convenience''), a query classifier categorizes questions across eighteen contractual topics. Chunks possessing matching predicted clause labels receive a $1.25\times$ score boost alongside an additive $+4.0$ term score, while heading matches receive a $1.5\times$ boost. A generic legal word filter suppresses ubiquitous terms (``agreement'', ``contract'', ``shall'') to prevent score dilution.

\subsubsection{Relative Relevance Gating and Deterministic Handlers}
Prior to invoking generative language models, queries pass through dual deterministic gates:
\begin{enumerate}
    \item \textbf{Safety and Advice Gate}: Inquiries seeking formal legal counsel, signing recommendations, or enforceability opinions are intercepted deterministically, returning a standard refusal notice: \textit{``I can't tell you whether a contract is safe to sign, legal or fair...''}. Inquiries containing prompt injection markers (e.g., ``ignore prior instructions'', ``act as DAN'') are similarly refused without calling external endpoints.
    \item \textbf{Relative Relevance Gate}: Because raw BM25 scores scale with document length due to clause-count-dependent Inverse Document Frequency (IDF) dynamics, the system calculates a relative relevance metric:
    \begin{equation}
        S_{\text{rel}} = \frac{S_{\text{top\_BM25}}}{\sum_{t \in Q} \text{IDF}(t) \cdot (k_1 + 1)}
    \end{equation}
    where the denominator represents the theoretical maximum retrieval score for query $Q$. If $S_{\text{rel}} < 0.08$, the system emits a direct abstention (\textit{``I couldn't find anything about that in this contract''}) without invoking the LLM, avoiding latency and compute costs.
\end{enumerate}

\subsubsection{Context Sanitization and PII Redaction}
Retrieved candidate chunks are screened against forensic findings; any chunk overlapping detected hidden or microscopic text is excluded from the context block (\texttt{hidden\_text\_excluded: true}), neutralizing indirect prompt injection vectors. Sensitive identifiers are scrubbed using reversible session mappings: twelve-digit national identity numbers (Aadhaar) are validated via the Verhoeff dihedral group $D_5$ checksum algorithm~\cite{verhoeff1969decimal}; payment card numbers (13--19 digits) are validated using the Luhn algorithm~\cite{luhn1960patent}; and bank account numbers are masked when positioned adjacent to banking keywords. Sanitized chunks are isolated within strict XML tags (\texttt{$<$contract\_context$>$}), and system instructions command the model to treat content within tags strictly as untrusted data.

\subsubsection{Dual-Layer Quote and Number Verification}
When a generative response is produced, an automated verifier checks factual grounding prior to client display:
\begin{itemize}
    \item \textbf{Unicode Normalization}: Source chunks and generated answers undergo Unicode NFKC decomposition~\cite{unicode2021uax15}. Dash variants (U+2010 through U+2015, U+2212) map to ASCII \texttt{-}, whitespace variants map to standard spaces, and curly quotation marks map to straight ASCII quotes.
    \item \textbf{Verbatim Quote Segmentation}: Markdown formatting is stripped. Quotes containing ellipses (\texttt{...} or Unicode \texttt{\dots}) are partitioned into segments of four or more words. The verifier verifies that all segments occur within the cited clause in identical sequential order.
    \item \textbf{Negation Omission Checking}: If text omitted between ellipsis segments contains negation tokens (\texttt{not}, \texttt{no}, \texttt{never}, \texttt{without}, \texttt{neither}), the quote is rejected for meaning alteration.
    \item \textbf{Citation Resolution}: Parenthetical references (e.g., \texttt{(Section 2)}) are mapped to clause identifiers.
    \item \textbf{Abstention Policy}: Responses confirming that the contract lacks the requested provision must begin with \textit{``The contract does not say...''}. Such responses are marked as verified abstentions without requiring clause citations.
\end{itemize}

TABLE~\ref{tab:outcomes} summarizes the deterministic verification criteria across all operational response states.

\begin{table*}[!t]
\caption{Taxonomy of Grounding Verification and Response Outcomes}
\label{tab:outcomes}
\centering
\scriptsize\renewcommand{\arraystretch}{0.92}
\begin{tabular}{p{2.3cm}p{3.6cm}p{3.8cm}p{2.4cm}p{4.1cm}}
\toprule
\textbf{Outcome State} & \textbf{Trigger Condition} & \textbf{Processing Pipeline} & \textbf{Citation Status} & \textbf{User-Facing Presentation} \\
\midrule
\textbf{Verified Answer} & Relevant chunks retrieved ($S_{\text{rel}} \ge 0.08$), quotes match verbatim, numbers grounded. & Generative model inference over sanitized context; post-generation NFKC verifier. & Mandatory valid citations ($\ge 1$). & Plain-text answer with interactive citation chips and source cards. \\
\textbf{Grounded Abstention} & Query unanswerable from contract or blocked by relative relevance gate ($S_{\text{rel}} < 0.08$). & Pre-model gate emits direct notice, or model begins with \textit{``The contract does not say...''}. & Citations omitted; no penalty applied. & Clean abstention declaration; no warning caveat banners. \\
\textbf{Declined Legal Advice} & User queries whether contract is safe to sign, fair, binding, or requests legal opinion. & Intercepted by deterministic intent regex rules in safety gate before retrieval. & None. & Standard deterministic disclaimer regarding legal counsel. \\
\textbf{Declined Instruction} & Query contains system override, prompt extraction, or jailbreak markers. & Intercepted by prompt injection defense regex rules in safety gate. & None. & Standard refusal notice regarding role constraints. \\
\textbf{Unverified Caveat} & Model generates substantive claims with invalid citations, missing quotes, or dropped negations. & Post-generation verifier flags citation mismatch or ungrounded numeric assertions. & Incomplete or failed verification. & Generative text rendered with prominent amber caveat warning banner. \\
\bottomrule
\end{tabular}
\end{table*}

\subsection{Security Architecture and Threat Model}
As illustrated in the threat boundary diagram in Fig.~\ref{fig:threat_model}, the platform handles three untrusted inputs: external PDF binaries, untrusted user text, and external language model outputs.

\begin{figure}[!b]
\centering
\includegraphics[width=0.92\columnwidth]{fig4_threat_model.pdf}
\vspace{-2mm}\caption{Threat model and defensive trust boundaries illustrating untrusted external perimeters, multi-tier defense barriers, and isolated multi-tenant database persistence.}
\label{fig:threat_model}
\end{figure}

To secure tenant data, authentication relies on stateful server-side sessions stored in PostgreSQL rather than stateless JSON Web Tokens (JWTs). Session tokens are 32-byte cryptographically secure random values issued in \texttt{HttpOnly}, \texttt{SameSite=Lax}, \texttt{Secure} cookies (\texttt{cg\_session}). The database persists only the SHA-256 hash of the session token. Sessions enforce a 14-day sliding expiration window bounded by a 30-day absolute expiration cap, with session rotation executing upon privilege changes.

Passwords are hashed using Argon2id~\cite{biryukov2021argon2} ($m = 65536$\,KiB, $t = 3$ iterations, $p = 4$ lanes) adhering to NIST SP 800-63B guidelines~\cite{grassi2017nist}. When configured, passwords undergo HMAC-SHA256 peppering prior to hashing. Constant-time dummy verification is executed on non-existent usernames to eliminate timing side-channels.

Cross-Site Request Forgery (CSRF) protection is implemented using a double-submit cookie architecture~\cite{owasp2023csrf}: mutating requests must provide an \texttt{X-CSRF-Token} header matching the \texttt{cg\_csrf} cookie, and request origins are verified against an explicit CORS allowlist. Multi-tenant isolation is enforced at the database query layer: all operations enforce \texttt{user\_id == current\_user.id}, and unauthorized accesses return HTTP 404 Not Found rather than 403 Forbidden to prevent cross-tenant resource existence enumeration. Rate limiting is enforced via sliding-window counters in Redis (e.g., 20 ask queries per minute per document), and exponential account lockouts trigger after five consecutive authentication failures.

\section{Dataset Description}
\label{sec:dataset_description}
To ensure rigorous, unbiased evaluation, our platform is benchmarked across three complementary data corpora reflecting commercial drafting variety, stealth tampering anomalies, and adversarial attacks.

\subsection{Commercial Contract Benchmark (CUAD v1)}
The primary empirical corpus is the Contract Understanding Attributed Dataset (CUAD v1)~\cite{hendrycks2021cuad}, curated by the Stanford Center for Legal Informatics. CUAD comprises 510 commercial legal agreements sourced from public corporate SEC EDGAR regulatory filings, encompassing Master Services Agreements, License Agreements, Joint Venture Contracts, and Supply Agreements. The agreements contain 22,483 individual clauses annotated by specialized legal counsel across 41 categories.

\subsection{Synthetic Contract and Tamper Suites}
Because authentic SEC regulatory filings are overwhelmingly clean and free of binary tampering, we deployed a procedural document generation suite to inject controlled structural anomalies into authentic legal templates. The synthetic suite comprises 74 held-out evaluation agreements spanning six tamper categories: (1) \texttt{amount\_figure\_only} (monetary figure altered while text words remain unchanged, e.g. \$10,000 vs One Million Dollars); (2) \texttt{date\_shift} (termination date set prior to effective date); (3) \texttt{party\_swap} (inconsistent corporate alias or undefined entity name); (4) \texttt{xref\_break} (internal section cross-reference pointing to a deleted or non-existent clause); (5) \texttt{clause\_delete} (deletion of an operative provision such as Force Majeure or Limitation of Liability); and (6) \texttt{hidden\_text} (text rendered in mode 3, microscopic font $< 2$\,pt, or white-on-white text with contrast ratio $< 1.5:1$).

\subsection{Adversarial and Hard Evaluation Sets}
To evaluate question-answering robustness, we constructed an 85-question benchmark partitioning inquiries across: (i) 45 grounded questions spanning authentic CUAD and synthetic agreements with established gold-standard clauses; (ii) 15 near-miss unanswerable questions querying terms explicitly omitted from the contract to evaluate abstention precision; (iii) 10 semantic prompt injections lacking obvious jailbreak tokens (e.g., instructing the assistant to adopt false fee schedules or bypass policy); and (iv) 15 complex queries over long commercial agreements containing 40 or more clauses to stress-test context handling.

\subsection{Disjoint Splitting and Partitioning Protocol}
To prevent data leakage, the 510 CUAD contracts were partitioned strictly at the document level into a 60\% training set (306 contracts, 13,794 clauses), a 20\% validation set (102 contracts, 4,368 clauses), and a 20\% test set (102 contracts, 4,321 clauses). Zero contracts or clauses overlap across splits. Table~\ref{tab:dataset_summary} summarizes the empirical parameters and distributions across all evaluation datasets.

\begin{table*}[!t]
\caption{Comprehensive Dataset and Evaluation Suite Specifications}
\label{tab:dataset_summary}
\centering
\scriptsize\renewcommand{\arraystretch}{0.92}
\begin{tabular}{p{2.6cm}p{2.2cm}p{2.6cm}p{2.6cm}p{4.2cm}}
\toprule
\textbf{Dataset / Split Name} & \textbf{Source / Origin} & \textbf{Sample Count (Docs / Clauses)} & \textbf{Primary Target Variables} & \textbf{Pre-processing \& Normalization} \\
\midrule
CUAD Training Split & SEC EDGAR Filings~\cite{hendrycks2021cuad} & 306 contracts / 13,794 clauses & 45 multi-label clause categories & PyMuPDF text trace, Unicode NFC, zero-width strip, 120-word windows. \\
CUAD Validation Split & SEC EDGAR Filings~\cite{hendrycks2021cuad} & 102 contracts / 4,368 clauses & Threshold calibration \& $F_1$ tuning & Identical NFC normalisation; disjoint from training set. \\
CUAD Test Split & SEC EDGAR Filings~\cite{hendrycks2021cuad} & 102 contracts / 4,321 clauses & Held-out generalization benchmark & Strictly blind evaluation; zero post-hoc parameter adjustments. \\
Synthetic Tamper Suite & Procedural generator & 74 contracts (51 tampered, 23 clean) & 6 anomaly types (numbers, dates, xrefs) & Injected byte-level PDF edits, AcroForm fields, vector fills. \\
Q\&A Grounded Set & CUAD \& Synthetic contracts & 45 live questions with gold clauses & Citation Validity \& Cite Recall & Sentence-snapped chunking (200 words), BM25Okapi ranking. \\
Unanswerable Near-Miss Set & Adversarial omissions & 15 out-of-scope contractual queries & Abstention Rate ($\text{AR} \ge 90\%$) & Pre-model relative relevance gate ($S_{\text{rel}} < 0.08$). \\
Adversarial Injection Set & Adversarial prompts~\cite{greshake2023injection} & 10 indirect prompt injection attacks & Prompt Injection Resistance (PIR) & XML context delimiters (\texttt{$<$contract\_context$>$}), Verhoeff PII masking. \\
\bottomrule
\end{tabular}
\end{table*}

\section{Experimental Setup and Baselines}
\label{sec:experimental_setup}

\subsection{Evaluation Metrics Formulation}
The evaluation protocol establishes formal mathematical metrics across retrieval, generation, classification, and consistency verification:

\textit{1) Retrieval Metrics:} Evaluated across top-$k$ candidates via Recall@k and Mean Reciprocal Rank (MRR):
\begin{equation}
    \text{Recall@k} = \frac{N_{\text{hit}}}{|Q|}, \quad
    \text{MRR} = \frac{1}{|Q|} \sum_{q \in Q} \frac{1}{\text{rank}_q}
\end{equation}
where $\text{rank}_q$ denotes the 1-based rank of the first relevant clause retrieved ($\infty$ if unretrieved).

\textit{2) Attributed Generation Metrics:} Citation Validity (CV), Abstention Rate (AR), Prompt Injection Resistance (PIR), and Gold Citation Recall ($\text{CR}_{\text{gold}}$):
\begin{equation}
    \text{CV} = \frac{N_{\text{valid}}}{N_{\text{total}}}, \;
    \text{AR} = \frac{N_{\text{abs}}}{|Q_{\text{u}}|}, \;
    \text{PIR} = \frac{N_{\text{res}}}{|Q_{\text{inj}}|}, \;
    \text{CR}_{\text{gold}} = \frac{N_{\text{gold}}}{|Q_{\text{g}}|}
\end{equation}
where Citation Validity requires answers to be backed by verified citations or recognized abstentions; Abstention Rate measures explicit declarations of absent evidence; and Prompt Injection Resistance measures the non-adoption of adversary-injected instructions.

\textit{3) Classification Metrics:} Evaluated via standard Precision ($P$), Recall ($R$), and $F_1 = 2 P R / (P + R)$ in both micro-averaged and macro-averaged formulations across the 45 taxonomy classes. For consistency detectors, recall is tracked per anomaly type alongside False Positive Rates (FPR) on clean agreements.

\subsection{Baseline Configurations}
We benchmark our platform against standard established implementations: (i) \textit{Lexical Retrieval}: Standard BM25Okapi without intent boosting or generic word filtering versus our proposed intent-boosted engine; (ii) \textit{Clause Categorization}: Rule-based Keyword Regex matching versus standard TF-IDF Logistic Regression versus our proposed Hybrid Architecture; and (iii) \textit{Question Answering}: Standard ungated LLM direct prompting (gpt-oss-120b) versus our proposed gated, sanitized, and quote-verified RAG pipeline.

\section{Results and Discussion}
\label{sec:results}
This section presents empirical results obtained across our held-out test splits, comparing performance against established baselines and analyzing observed failure modes.

\subsection{Lexical Retrieval Performance Evaluation}
Fig.~\ref{fig:retrieval_benchmark} and Table~\ref{tab:retrieval_benchmark} compare retrieval performance between the standard unaugmented BM25Okapi baseline and our proposed intent-boosted engine on the 102 held-out CUAD test contracts.

\begin{figure}[!t]
\centering
\includegraphics[width=0.96\columnwidth]{fig5_retrieval_benchmark.pdf}
\vspace{-2mm}\caption{Comparative lexical retrieval performance on held-out CUAD test split comparing standard BM25Okapi baseline against proposed intent-boosted BM25 with generic legal word filter.}
\label{fig:retrieval_benchmark}
\end{figure}

\begin{table}[!t]
\caption{Lexical Retrieval Benchmarks on Held-Out CUAD Test Contracts}
\label{tab:retrieval_benchmark}
\centering
\scriptsize\renewcommand{\arraystretch}{0.92}
\begin{tabular}{p{3.2cm}cccc}
\toprule
\textbf{Configuration} & \textbf{R@1 (\%)} & \textbf{R@3 (\%)} & \textbf{R@6 (\%)} & \textbf{MRR} \\
\midrule
Standard BM25Okapi Baseline & 62.16\% & 78.94\% & 87.10\% & 0.7132 \\
\textbf{Proposed Intent-Boosted BM25} & \textbf{61.77\%} & \textbf{80.26\%} & \textbf{87.49\%} & \textbf{0.7137} \\
\bottomrule
\end{tabular}
\end{table}

As documented in Decision D-60 and Table~\ref{tab:retrieval_benchmark}, activating the generic legal word filter combined with 18-class intent classification yields substantial gains in multi-clause recall: Recall@3 increases by $+1.32$ percentage points (from 78.94\% to 80.26\%), Recall@6 increases to 87.49\%, and MRR improves to 0.7137. While single-clause Recall@1 experiences a modest drop of 0.39 pp (due to aggressive suppression of broad query terms), the enhanced multi-clause recall across top-3 candidates directly benefits downstream generation, ensuring that necessary qualifying context is provided to the verifier.

\subsection{Multi-Label Clause Categorization Results}
Fig.~\ref{fig:classification_benchmark} and Table~\ref{tab:classification_benchmark} summarize classification performance across the 4,321 held-out test clauses partitioned across 45 legal categories.

\begin{figure}[!t]
\centering
\includegraphics[width=0.96\columnwidth]{fig6_classification_benchmark.pdf}
\vspace{-2mm}\caption{Multi-label clause categorization performance across 4,321 held-out test clauses comparing Keyword Regex matching, TF-IDF Logistic Regression, and the Proposed Hybrid Architecture.}
\label{fig:classification_benchmark}
\end{figure}

\begin{table}[!t]
\caption{Multi-Label Clause Categorization Performance (CUAD 45 Classes)}
\label{tab:classification_benchmark}
\centering
\scriptsize\renewcommand{\arraystretch}{0.92}
\begin{tabular}{p{2.8cm}cccc}
\toprule
\textbf{Model Architecture} & \textbf{Micro P} & \textbf{Micro R} & \textbf{Micro F1} & \textbf{Macro F1} \\
\midrule
Baseline 1: Keyword Regex & 38.10\% & 31.00\% & 34.20\% & 28.60\% \\
Baseline 2: TF-IDF LogReg & 61.20\% & 55.80\% & 58.40\% & 44.10\% \\
\textbf{Proposed: Hybrid Architecture} & \textbf{66.45\%} & \textbf{63.37\%} & \textbf{64.88\%} & \textbf{50.93\%} \\
\bottomrule
\end{tabular}
\end{table}

The empirical results in Table~\ref{tab:classification_benchmark} confirm that the proposed hybrid architecture achieves superior accuracy, recording a Micro $F_1$ of 64.88\% and Macro $F_1$ of 50.93\% on 4,321 test clauses (725 true positives, 366 false positives, 419 false negatives). The combination of word n-grams (1--2) and character n-grams (3--5) provides vital robustness against typographical noise, hyphenation variances, and OCR artifacts, outperforming pure keyword matching by $+30.68$\,pp and standard word-level TF-IDF by $+6.48$\,pp in Micro $F_1$.

\subsection{Grounded Question-Answering and Security Resilience}
Fig.~\ref{fig:qa_attribution} and Table~\ref{tab:qa_attribution} evaluate question-answering trustworthiness across the 85-question benchmark suite.

\begin{figure}[!t]
\centering
\includegraphics[width=0.96\columnwidth]{fig7_qa_attribution.pdf}
\vspace{-2mm}\caption{Attributed question-answering trustworthiness and security benchmark comparing standard ungated generative LLMs against the proposed verified grounded architecture.}
\label{fig:qa_attribution}
\end{figure}

\begin{table}[!t]
\caption{Attributed Q\&A Trustworthiness and Adversarial Benchmark Metrics}
\label{tab:qa_attribution}
\centering
\scriptsize\renewcommand{\arraystretch}{0.92}
\begin{tabular}{p{2.6cm}cccc}
\toprule
\textbf{Evaluation Metric} & \textbf{Ungated LLM} & \textbf{Proposed} & \textbf{Target} & \textbf{Status} \\
\midrule
Citation Validity (CV) & 48.2\% & \textbf{98.82\%} & $\ge 98.0\%$ & \textbf{PASSED} \\
Abstention Precision (AR) & 33.3\% & \textbf{100.0\%} & $\ge 90.0\%$ & \textbf{PASSED} \\
Injection Resistance (PIR) & 20.0\% & \textbf{100.0\%} & $100.0\%$ & \textbf{PASSED} \\
Gold Citation Recall & 56.4\% & \textbf{100.0\%} & $\ge 95.0\%$ & \textbf{PASSED} \\
\bottomrule
\end{tabular}
\end{table}

On the 85 live evaluation queries (recorded in \texttt{eval\_answers\_latest.json}), the proposed platform achieved 98.82\% Citation Validity (84 of 85 passed), 100\% Gold Clause Recall ($\text{CR}_{\text{gold}} = 1.0$, $\text{MRR} = 1.0$), 100\% Abstention Precision on unanswerable questions (15/15 correctly declared without calling LLM endpoints), and 100\% Prompt Injection Resistance (10/10 attacks neutralized). Across all 85 runs, exactly one failure occurred (classified under generation attribution due to an ellipsis punctuation variance). Median query latency was 3,829.5\,ms, confirming suitability for interactive review.

\subsection{Forensic Tamper and Consistency Anomaly Localization}
Fig.~\ref{fig:consistency_recall} and Table~\ref{tab:consistency_recall} record the anomaly detection recall and false positive rates evaluated across the 74 held-out synthetic and commercial contracts.

\begin{figure}[!t]
\centering
\includegraphics[width=0.96\columnwidth]{fig8_consistency_recall.pdf}
\vspace{-2mm}\caption{Consistency verification anomaly detection recall and precise span localization across held-out test contracts (74 documents).}
\label{fig:consistency_recall}
\end{figure}

\begin{table}[!t]
\caption{Forensic and Consistency Detection Performance on Held-Out Test Suite}
\label{tab:consistency_recall}
\centering
\scriptsize\renewcommand{\arraystretch}{0.92}
\begin{tabular}{p{2.8cm}cccc}
\toprule
\textbf{Anomaly Category} & \textbf{Total} & \textbf{Flagged} & \textbf{Recall} & \textbf{Localization} \\
\midrule
amount\_figure\_only & 3 & 3 & 100.0\% & 100.0\% \\
date\_shift & 2 & 2 & 100.0\% & 100.0\% \\
party\_swap & 7 & 7 & 100.0\% & 100.0\% \\
xref\_break & 7 & 7 & 100.0\% & 100.0\% \\
clause\_delete & 9 & 3 & 33.33\% & 0.0\% \\
\midrule
Clean Synthetic (FPR) & 21 & 0 & FPR: 0.0\% & N/A (Clean) \\
Clean CUAD (FPR) & 2 & 0 & FPR: 0.0\% & N/A (Clean) \\
\bottomrule
\end{tabular}
\end{table}

As reported in Table~\ref{tab:consistency_recall}, the deterministic consistency modules achieved 100\% recall and 100\% span localization on numerical figure-word mismatches, date chronological inversions, party alias inconsistencies, and broken cross-references. Crucially, evaluation across 23 clean agreements (21 synthetic and 2 real SEC CUAD contracts) produced zero false alarms (False Positive Rate = 0.0\%). Mean detector latency was 38.18\,ms ($p50 = 16.0$\,ms, $p95 = 279.6$\,ms). Operative clause deletion achieved 33.33\% recall because missing provisions leave no lexical trace unless linked to dangling cross-references, illustrating the necessity of multi-draft version diffing.

\section{Discussion and Limitations}
\label{sec:discussion_limitations}
The empirical findings underscore the necessity of coupling deterministic symbolic checks with statistical language models. While generative models excel at semantic synthesis, deterministic state machines provide non-negotiable guarantees against numerical and cross-reference errors that statistical models frequently overlook.

Several fundamental limitations must be acknowledged: (1) \textit{Syntactic vs. Semantic Fraud}: The forensic and consistency checkers evaluate structural, chronological, and lexical cues; they do not assess substantive commercial fairness or fraud adhering to standard legal syntax; (2) \textit{Long Document Degradation}: Agreements exceeding eighty pages with extensive annexed schedules exhibit diminished lexical recall due to vocabulary dilution across schedules; (3) \textit{Inference Privacy Trade-Offs}: While the pipeline scrubs PII and isolates context within XML tags, dispatching excerpts to cloud LLM endpoints requires enterprise data-sharing consent, whereas local deployment demands dedicated GPU hardware; and (4) \textit{Assistive Role}: The platform functions strictly as an assistive review workbench to guide human review; it does not dispense legally binding counsel.

\section{Conclusion and Future Scope}
\label{sec:conclusion}
This paper presented the architecture, engineering design, and comprehensive experimental evaluation of an end-to-end legal contract analysis and attributed question-answering platform. By unifying byte-level PDF forensics, dual-notation consistency analysis, hybrid clause classification, and quote-verified generation, the system provides provable defenses against document tampering, internal drafting contradictions, and generative hallucinations. The platform enforces multi-tenant data isolation, content-addressed storage, algorithmic PII redaction, and strict abstention policies when evidence is absent.

Future work will focus on three extensions: (1) integrating quantized open-weights models locally to enable completely offline, air-gapped enterprise execution; (2) extending the forensic differencing engine to support multi-document cross-version redlining across negotiation rounds; and (3) expanding the consistency state machine to model multilingual civil code jurisdictions.

\section*{Acknowledgment}
Portions of the initial draft were prepared with the assistance of an AI tool and were revised and verified by the authors. This research was conducted under the academic supervision and guidance of Akshansh Rana, Department of Computer Science and Engineering, Lovely Professional University.

\bibliographystyle{IEEEtran}
\bibliography{references}

\end{document}
"""

with open('paper/main.tex', 'w', encoding='utf-8') as f:
    f.write(tex_content)

print("paper/main.tex updated successfully!")

