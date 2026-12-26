
import fitz

def pdf_to_images(
    pdf_bytes: bytes,
    dpi: int = 200
) -> list[bytes]:
    """
    Convert PDF pages into PNG images.

    Args:
        pdf_bytes: PDF file content in bytes.
        dpi: Resolution used for rendering PDF pages.

    Returns:
        A list containing PNG image bytes for each page.
    """

    images = []

    # Open PDF from memory
    pdf_document = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    try:
        # Process each PDF page
        for page in pdf_document:

            # Render page as an image
            pix = page.get_pixmap(
                dpi=dpi, # Set the resolution used to render each PDF page as an image.

                alpha=False
            )

            # Convert rendered page to PNG bytes
            image_bytes = pix.tobytes("png")

            images.append(image_bytes)

    finally:
        pdf_document.close()

    return images
