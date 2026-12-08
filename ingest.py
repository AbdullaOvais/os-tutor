# import sys

# import config
# from chunker import make_chunks
# from loader import load_pages

# pages = load_pages()
# chunks = make_chunks(pages, config.CHUNK_SIZE, config.CHUNK_OVERLAP)
# print(f"{len(pages)} pages -> {len(chunks)} chunks")

# # Show the first detected sections so you can check the PDF was read correctly
# seen = []
# for c in chunks:
#     if c["section"] and c["section"] not in seen:
#         seen.append(c["section"])
#         if len(seen) <= 20:
#             print(f"  {c['section']:<8} {c['title']}  (p.{c['page']})")
# print(f"Detected {len(seen)} sections")

# if "--preview" in sys.argv:
#     sys.exit()

# from store import Store  # imported here so --preview doesn't load the model

# store = Store()
# store.reset()
# store.add(chunks)
# print(f"Done. {store.count()} chunks saved in {config.DB_DIR}/")




import sys

import config
from chunker import make_chunks, read_toc
from loader import load_front_pages, load_pages

toc = read_toc(load_front_pages())
print(f"Section titles read from Contents: {len(toc)}")

pages = load_pages()
chunks = make_chunks(pages, config.CHUNK_SIZE, config.CHUNK_OVERLAP, toc)
print(f"{len(pages)} pages -> {len(chunks)} chunks")

# Show the first detected sections so you can check the PDF was read correctly
seen = []
for c in chunks:
    if c["section"] and c["section"] not in seen:
        seen.append(c["section"])
        if len(seen) <= 20:
            print(f"  {c['section']:<8} {c['title']}  (p.{c['page']})")
print(f"Detected {len(seen)} sections")

if "--preview" in sys.argv:
    sys.exit()

from store import Store  # imported here so --preview doesn't load the model

store = Store()
store.reset()
store.add(chunks)
print(f"Done. {store.count()} chunks saved in {config.DB_DIR}/")
