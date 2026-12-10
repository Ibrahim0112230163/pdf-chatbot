"""Extract all pages and combine native text with verified book-specific assets."""
import hashlib
import argparse
import json
import re
from pathlib import Path

import pymupdf

from app.retrieval import VectorStore

ROOT = Path(__file__).resolve().parents[1]
CHAPTERS = {
    5: "1 What Is Machine Learning?", 10: "2 Foundations: Data, Probability and Optimisation",
    15: "3 Linear Models for Regression", 20: "4 Linear Models for Classification",
    24: "5 Model Evaluation and Selection", 29: "6 Nearest Neighbours and Naïve Bayes",
    33: "7 Trees, Ensembles and Support Vector Machines", 38: "8 Neural Networks",
    43: "9 Unsupervised Learning", 47: "A Practical Guide and Further Reading",
}


def clean(text):
    text = re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", text)
    return re.sub(r"\s+", " ", text).strip()


def caption_block(page, label):
    for block in page.get_text("blocks"):
        if block[4].startswith(label + ". "):
            return block
    raise ValueError(f"Caption not found: {label}")


def ingest(pdf: Path = ROOT / "data/Machine_Learning_Essentials.pdf", out: Path = ROOT / "data", semantic: bool = True):
    annotations = json.loads((ROOT / "data/annotations.json").read_text(encoding="utf-8"))
    fingerprint = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if fingerprint != annotations["pdf_sha256"]:
        raise ValueError("PDF differs from the reviewed reference. Its annotations must be reviewed again.")
    with pymupdf.open(pdf) as document:
        if len(document) != 48:
            raise ValueError("Expected the 48-page reference book")
        out.mkdir(parents=True, exist_ok=True)
        (out / "pages").mkdir(exist_ok=True)
        (out / "figures").mkdir(exist_ok=True)
        chunks, exclusions = [], {}

        def add(kind, page, section, label, text, **extra):
            chunk = dict(id=f"c{len(chunks):04d}",type=kind,page=page,section=section,
                         label=label,text=text,**extra)
            chunks.append(chunk)
            return chunk

        for table in annotations["tables"]:
            page = document[table["page"]-1]
            caption = caption_block(page, table["label"])
            # Tables have small type; the next body paragraph / heading ends the region.
            bottom = 680.0
            for block in page.get_text("dict")["blocks"]:
                if "lines" not in block or block["bbox"][1] <= caption[3]:
                    continue
                spans = [s for line in block["lines"] for s in line["spans"]]
                if spans and max(s["size"] for s in spans) > 10:
                    bottom = min(bottom, block["bbox"][1]-2)
            rect = [40,caption[1]-2,470,bottom]
            exclusions.setdefault(table["page"],[]).append(rect)
            cols, rows = table["columns"], table["rows"]
            assert all(len(row) == len(cols) for row in rows)
            markdown = " | ".join(cols) + "\n" + " | ".join("---" for _ in cols)
            markdown += "\n" + "\n".join(" | ".join(map(str,row)) for row in rows)
            # Repeat column names in a row-wise representation for retrieval.
            relationships = "\n".join("; ".join(f"{c}: {v}" for c,v in zip(cols,row)) for row in rows)
            add("table",table["page"],table["section"],table["label"],
                clean(caption[4])+"\n"+markdown+"\nRow relationships:\n"+relationships,
                columns=cols,rows=rows,bbox=rect,caption=clean(caption[4]))

        for fig in annotations["figures"]:
            page = document[fig["page"]-1]
            caption = caption_block(page,fig["label"])
            rect = [40,fig["top"],470,caption[3]+3]
            if rect[1] >= rect[3]:
                raise ValueError(f"Invalid figure bounds: {fig['label']}")
            exclusions.setdefault(fig["page"],[]).append(rect)
            name = fig["label"].replace(" ","_")+".png"
            page.get_pixmap(matrix=pymupdf.Matrix(2,2),clip=pymupdf.Rect(rect)).save(out / "figures" / name)
            add("figure",fig["page"],fig["section"],fig["label"],
                clean(caption[4])+"\n"+fig["description"],caption=clean(caption[4]),bbox=rect,
                image=f"figures/{name}")

        for formula in annotations["formulas"]:
            add("formula",formula["page"],formula["section"],formula["label"],formula["text"],
                formula_id=formula["id"],constants=formula["constants"])

        section = "Preface"
        for number,page in enumerate(document,1):
            (out / "pages" / f"{number:02}.txt").write_text(page.get_text(),encoding="utf-8")
            if number <= 4:
                continue  # Front matter is retained, not used as answer evidence.
            if number in CHAPTERS:
                section = CHAPTERS[number]
            parts = []

            def flush():
                if parts:
                    add("text",number,section,"","\n\n".join(parts))
                    parts.clear()

            for block in page.get_text("dict")["blocks"]:
                if "lines" not in block:
                    continue
                rect = pymupdf.Rect(block["bbox"])
                if rect.y0 < 45 or rect.y0 > 680:
                    continue  # Running headers and page numbers.
                spans = [s for line in block["lines"] for s in line["spans"]]
                raw = "\n".join("".join(s["text"] for s in line["spans"]) for line in block["lines"])
                text = clean(raw)
                size = max(s["size"] for s in spans)
                if text == "Exercises":
                    break  # Exercise prompts are not evidence of their answers.
                if size > 20:
                    continue  # Chapter artwork/title; section headings carry metadata.
                if re.match(r"^[1-9A]\.\d+\s+",text) and size > 13:
                    flush()
                    section = text
                    continue
                if any(pymupdf.Rect(r).contains(rect.tl + (rect.br-rect.tl)*0.5)
                       for r in exclusions.get(number,[])):
                    continue
                if text:
                    parts.append(text)
            flush()
        (out / "chunks.json").write_text(json.dumps(chunks,ensure_ascii=False,indent=2),encoding="utf-8")
        VectorStore.build(chunks,out / "index")
        semantic_metadata = None
        if semantic:
            from app.semantic import SemanticStore
            semantic_metadata = SemanticStore.build(chunks,out / "index")
        manifest = dict(pdf_sha256=fingerprint,pages=len(document),chunks=len(chunks),
                        tables=len(annotations["tables"]),figures=len(annotations["figures"]),
                        formulas=len(annotations["formulas"]),
                        embedding="BGE-small semantic + TF-IDF lexical; NumPy cosine search" if semantic else "TF-IDF lexical; NumPy cosine search",
                        semantic=semantic_metadata,
                        max_chunk_words=max(len(c["text"].split()) for c in chunks))
        (out / "manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
        print(json.dumps(manifest,indent=2))
        return chunks


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--lexical-only",action="store_true",help="Skip model download; use RETRIEVAL_MODE=lexical at runtime")
    args = parser.parse_args()
    ingest(semantic=not args.lexical_only)
