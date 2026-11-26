import pymupdf

doc = pymupdf.open("ClauseGuard_Project_Results_Report.pdf")
print("Total page count:", len(doc))
for i, page in enumerate(doc):
    text = page.get_text().strip()
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    print(f"\n--- PAGE {i+1} ({len(lines)} lines) ---")
    print("Top 2 lines:", lines[:2])
    print("Bottom 2 lines:", lines[-2:])
