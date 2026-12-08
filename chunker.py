# import re

# # A heading on its own line, like "6.3 Peterson's Solution" or "10.4.2 FIFO Page Replacement"
# HEADING_RE = re.compile(r"^[ \t]*(\d{1,2}\.\d{1,2}(?:\.\d{1,2})?)[ \t]+([A-Z][^\n]{2,80}?)[ \t]*$", re.M)


# def is_contents_or_index(text):
#     """Contents and index pages: most lines end with page numbers. We skip them."""
#     lines = [l.strip() for l in text.splitlines() if l.strip()]
#     if len(lines) < 3:
#         return False
#     numbered = sum(1 for l in lines if re.search(r"(\.{2,}\s*|\s)\d{1,4}(,\s*\d{1,4})*$", l))
#     return numbered / len(lines) > 0.5


# def find_headings(text):
#     """Return [(position, "6.3", "Peterson's Solution"), ...] in book order, ignoring noise."""
#     found, last = [], None
#     for m in HEADING_RE.finditer(text):
#         num, title = m.group(1), m.group(2).strip()
#         if re.search(r"(\.{3,}|\s\d{1,4})$", title) or title.endswith(":"):
#             continue
#         key = tuple(int(x) for x in num.split("."))
#         if last is not None:
#             if key[0] not in (last[0], last[0] + 1):  # chapter stays the same or goes up by one
#                 continue
#             if key[0] == last[0] and key <= last:       # section numbers must increase
#                 continue
#         found.append((m.start(), num, title))
#         last = key
#     return found


# def split_text(text, size, overlap):
#     """Cut text into pieces of about `size` characters, preferring paragraph/sentence ends."""
#     pieces, start = [], 0
#     while start < len(text):
#         end = min(start + size, len(text))
#         if end < len(text):
#             window = text[start:end]
#             for sep in ["\n\n", "\n", ". ", " "]:
#                 cut = window.rfind(sep)
#                 if cut > size // 2:
#                     end = start + cut + len(sep)
#                     break
#         if text[start:end].strip():
#             pieces.append((start, text[start:end].strip()))
#         if end >= len(text):
#             break
#         start = max(end - overlap, start + 1)
#     return pieces


# def make_chunks(pages, size=1200, overlap=200):
#     pages = [p for p in pages if not is_contents_or_index(p["text"])]

#     # join all pages into one text, remembering where each page starts
#     full, page_starts = "", []
#     for p in pages:
#         page_starts.append((len(full), p["page"]))
#         full += p["text"] + "\n\n"

#     headings = find_headings(full)
#     bounds = [0] + [h[0] for h in headings] + [len(full)]
#     labels = [None] + headings

#     chunks = []
#     # chunk each section separately, so one chunk never mixes two sections
#     for seg_start, seg_end, heading in zip(bounds, bounds[1:], labels):
#         segment = full[seg_start:seg_end]
#         for offset, piece in split_text(segment, size, overlap):
#             pos = seg_start + offset
#             page = [pg for s, pg in page_starts if s <= pos][-1]
#             section, title = (heading[1], heading[2]) if heading else ("", "")
#             chapter = int(section.split(".")[0]) if section else 0
#             header = f"[Ch {chapter} | {section} {title}]" if section else "[Front matter]"
#             chunks.append({
#                 "id": f"chunk-{len(chunks)}",
#                 "text": f"{header}\n{piece}",
#                 "section": section, "title": title, "chapter": chapter, "page": page,
#             })
#     return chunks




import re

# A heading line: "6.3 Peterson's Solution", "6.3Peterson's Solution", or just "6.3" on its own line
HEADING_RE = re.compile(r"^[ \t]*(\d{1,2}\.\d{1,2}(?:\.\d{1,2})?)[ \t]*([A-Z][^\n]{2,80}?)?[ \t]*$", re.M)

# A contents line: "1.1 What Operating Systems Do 3"
TOC_RE = re.compile(r"^[ \t]*(\d{1,2}\.\d{1,2}(?:\.\d{1,2})?)[ \t]*([A-Za-z][^\n]*?)[ .]*(\d{1,4})[ \t]*$", re.M)


def read_toc(front_pages):
    """Read section titles from the Contents pages: {"1.1": "What Operating Systems Do", ...}"""
    titles = {}
    for text in front_pages:
        for num, title, _page in TOC_RE.findall(text):
            titles.setdefault(num, title.strip())
    return titles


def is_contents_or_index(text):
    """Contents and index pages: most lines end with page numbers. We skip them."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if len(lines) < 3:
        return False
    numbered = sum(1 for l in lines if re.search(r"(\.{2,}\s*|\s)\d{1,4}(,\s*\d{1,4})*$", l))
    return numbered / len(lines) > 0.5


def find_headings(text, toc=None):
    """Return [(position, "6.3", "Peterson's Solution"), ...] in book order, ignoring noise."""
    toc = toc or {}
    found, last = [], None
    for m in HEADING_RE.finditer(text):
        num, title = m.group(1), (m.group(2) or "").strip()
        if title and (re.search(r"(\.{3,}|\s\d{1,4})$", title) or title.endswith(":")):
            continue
        if not title:
            if num not in toc:        # a bare number counts only if Contents lists that section
                continue
            title = toc[num]
        elif num in toc:
            title = toc[num]          # Contents titles are cleaner than the page text
        key = tuple(int(x) for x in num.split("."))
        if last is not None:
            if key[0] not in (last[0], last[0] + 1):  # chapter stays the same or goes up by one
                continue
            if key[0] == last[0] and key <= last:       # section numbers must increase
                continue
        found.append((m.start(), num, title))
        last = key
    return found


def split_text(text, size, overlap):
    """Cut text into pieces of about `size` characters, preferring paragraph/sentence ends."""
    pieces, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            window = text[start:end]
            for sep in ["\n\n", "\n", ". ", " "]:
                cut = window.rfind(sep)
                if cut > size // 2:
                    end = start + cut + len(sep)
                    break
        if text[start:end].strip():
            pieces.append((start, text[start:end].strip()))
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return pieces


def make_chunks(pages, size=1200, overlap=200, toc=None):
    pages = [p for p in pages if not is_contents_or_index(p["text"])]

    # join all pages into one text, remembering where each page starts
    full, page_starts = "", []
    for p in pages:
        page_starts.append((len(full), p["page"]))
        full += p["text"] + "\n\n"

    headings = find_headings(full, toc)
    bounds = [0] + [h[0] for h in headings] + [len(full)]
    labels = [None] + headings

    chunks = []
    # chunk each section separately, so one chunk never mixes two sections
    for seg_start, seg_end, heading in zip(bounds, bounds[1:], labels):
        segment = full[seg_start:seg_end]
        for offset, piece in split_text(segment, size, overlap):
            pos = seg_start + offset
            page = [pg for s, pg in page_starts if s <= pos][-1]
            section, title = (heading[1], heading[2]) if heading else ("", "")
            chapter = int(section.split(".")[0]) if section else 0
            header = f"[Ch {chapter} | {section} {title}]" if section else "[Front matter]"
            chunks.append({
                "id": f"chunk-{len(chunks)}",
                "text": f"{header}\n{piece}",
                "section": section, "title": title, "chapter": chapter, "page": page,
            })
    return chunks

