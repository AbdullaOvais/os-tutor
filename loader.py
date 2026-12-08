# from pypdf import PdfReader

# import config


# def load_pages():
#     """Read the PDF and return [{"page": printed_page_number, "text": "..."}, ...]."""
#     reader = PdfReader(config.PDF_PATH)
#     last = config.LAST_PAGE or len(reader.pages)
#     pages = []
#     for i in range(config.FIRST_PAGE, last + 1):
#         text = reader.pages[i - 1].extract_text() or ""
#         if text.strip():
#             pages.append({"page": i - config.PAGE_OFFSET, "text": text})
#     return pages


from pypdf import PdfReader

import config


def load_pages():
    """Read the PDF and return [{"page": printed_page_number, "text": "..."}, ...]."""
    reader = PdfReader(config.PDF_PATH)
    last = config.LAST_PAGE or len(reader.pages)
    pages = []
    for i in range(config.FIRST_PAGE, last + 1):
        text = reader.pages[i - 1].extract_text() or ""
        if text.strip():
            pages.append({"page": i - config.PAGE_OFFSET, "text": text})
    return pages


def load_front_pages():
    """Text of the pages before Chapter 1 (cover, contents). Used only to read section titles."""
    reader = PdfReader(config.PDF_PATH)
    return [reader.pages[i].extract_text() or "" for i in range(config.FIRST_PAGE - 1)]