import fitz


def extract_pdf_text(file_path: str):

    extracted_pages = []

    try:

        # Open the PDF
        pdf_document = fitz.open(file_path)

        # Check whether PDF is password protected
        if pdf_document.is_encrypted:
            raise ValueError("Password-protected PDFs are not supported.")

        # Check whether PDF contains pages
        if pdf_document.page_count == 0:
            raise ValueError("PDF contains no pages.")

        # Extract text page by page
        for page_number, page in enumerate(pdf_document, start=1):

            page_text = page.get_text("text").strip()

            extracted_pages.append({
                "pageNumber": page_number,
                "text": page_text
            })

        pdf_document.close()

        # Check whether any readable text was extracted
        if not any(page["text"] for page in extracted_pages):
            raise ValueError(
                "No readable text found. This may be a scanned PDF."
            )

        return extracted_pages

    except fitz.FileDataError as error:

        raise ValueError("Invalid or corrupted PDF file.") from error

    except fitz.EmptyFileError as error:

        raise ValueError("PDF file is empty.") from error