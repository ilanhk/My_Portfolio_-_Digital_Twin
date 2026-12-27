from pathlib import Path

import chromadb
import frontmatter
from pypdf import PdfReader

AI_DIR = Path(__file__).resolve().parent.parent
CONTENT_DIR = AI_DIR / "content"
KB_DIR = AI_DIR / "kb"

MAX_WORDS = 600


def split_long(text: str) -> list[str]:
    """Most files stay as one chunk. Only split very long ones, on paragraphs."""
    if len(text.split()) <= MAX_WORDS:
        return [text]
    chunks, cur = [], ""
    for para in text.split("\n\n"):
        if len((cur + para).split()) > MAX_WORDS and cur:
            chunks.append(cur.strip())
            cur = ""
        cur += para + "\n\n"
    if cur.strip():
        chunks.append(cur.strip())
    return chunks


def flat(value) -> str:
    # Chroma metadata only accepts str/int/float/bool, so join lists
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return "" if value is None else str(value)


def load_chunks() -> tuple[list[str], list[str], list[dict]]:
    ids, docs, metas = [], [], []

    for md_file in sorted(CONTENT_DIR.rglob("*.md")):
        path = md_file.relative_to(CONTENT_DIR).as_posix()
        if path == "faqs/to-add.md":
            continue
        post = frontmatter.load(md_file, encoding="utf-8")
        title = post.get("title", path)

        for i, chunk in enumerate(split_long(post.content)):
            ids.append(f"{path}#{i}")
            docs.append(f"{title}\n\n{chunk}")  # title helps retrieval
            metas.append({
                "type": flat(post.get("type")),
                "title": flat(title),
                "company": flat(post.get("company")),
                "themes": flat(post.get("themes")),
                "repo": flat(post.get("repo")),
                "source": path,
            })
            
    pdf_path = CONTENT_DIR / "profile" / "linkedin.pdf"
    reader = PdfReader(pdf_path)
    extracted_pages = 0

    for page_number, page in enumerate(reader.pages, start=1):
        content = (page.extract_text() or "").strip()
        if not content:
            continue

        extracted_pages += 1
        for chunk_number, chunk in enumerate(split_long(content)):
            ids.append(f"profile/linkedin.pdf#page{page_number}-{chunk_number}")
            docs.append(f"LinkedIn profile, page {page_number}\n\n{chunk}")
            metas.append({
                "type": "profile",
                "title": f"LinkedIn profile, page {page_number}",
                "company": "",
                "themes": "career, experience, education",
                "repo": "",
                "source": "profile/linkedin.pdf",
            })

    if extracted_pages == 0:
        raise ValueError("No text could be extracted from the LinkedIn PDF")

    return ids, docs, metas


def main() -> None:
    # Read everything first so a failure doesn't destroy the existing index
    ids, docs, metas = load_chunks()
    if not ids:
        raise SystemExit(f"No markdown files found in {CONTENT_DIR}")

    client = chromadb.PersistentClient(path=str(KB_DIR))

    # full rebuild every time: no stale chunks
    try:
        client.delete_collection("twin")
    except Exception:
        pass
    col = client.create_collection("twin", metadata={"hnsw:space": "cosine"})

    col.add(ids=ids, documents=docs, metadatas=metas)
    print(f"Indexed {len(ids)} chunks from {len({m['source'] for m in metas})} files")


if __name__ == "__main__":
    main()