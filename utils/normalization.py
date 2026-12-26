
import re
import unicodedata
from rapidfuzz import fuzz

# Standardize common Arabic letter variations
_VARIANTS = str.maketrans({
    "أ": "ا",
    "إ": "ا",
    "آ": "ا",
    "ى": "ي",
    "ة": "ه",
    "ڤ": "ف",
    "ڨ": "ف",
    "ڢ": "ف",
    "پ": "ب",
    "چ": "ج",
    "گ": "ك",
    "ک": "ك",
    "ژ": "ز",
    "ی": "ي",
})


def normalize_drug_name(name: str) -> str:
    """
    Normalize Arabic and English drug names.

    Steps:
    1. Apply Unicode normalization.
    2. Remove invisible Unicode characters.
    3. Remove Arabic diacritics and tatweel.
    4. Standardize Arabic letter variations.
    5. Remove punctuation.
    6. Normalize spaces and English letter case.
    """

    if not isinstance(name, str):
        return ""

    # Apply Unicode normalization
    name = unicodedata.normalize("NFKC", name)

    # Remove invisible Unicode formatting characters
    name = "".join(
        char for char in name
        if unicodedata.category(char) != "Cf"
    )

    # Remove Arabic diacritics and tatweel
    name = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", name)

    # Standardize Arabic letter variations
    name = name.translate(_VARIANTS)

    # Convert English characters to lowercase
    name = name.casefold()

    # Remove punctuation and special characters
    name = re.sub(r"[^\w\s]", " ", name)

    # Normalize multiple spaces
    name = re.sub(r"\s+", " ", name).strip()

    return name

# Extract Drug Strengths
def extract_strengths(text: str) -> list[str]:
    pattern = r'\d+(?:[.,]\d+)?\s*(?:mg/ml|mcg/ml|mg|mcg|ml|g|%)'

    strengths = re.findall(  # Find all strength values matching the pattern (case-insensitive)
        pattern,
        str(text or ""),
        flags=re.IGNORECASE
    )

    strengths = [     # Remove extra spaces and convert units to lowercase

        re.sub(r'\s+', '', s).lower()
        for s in strengths
    ]

    return sorted(strengths) # Sort the extracted strengths to ensure consistent comparison


# Compare Drug Strengths
def compare_strengths(extracted: str, ground_truth: str) -> bool:
    extracted_strengths = extract_strengths(extracted)
    gt_strengths = extract_strengths(ground_truth)

    return extracted_strengths == gt_strengths


# Compare Drug Names
def drug_names_match(
    extracted: str,
    ground_truth: str,
    threshold: float = 95
) -> tuple[bool, float]:

    extracted = normalize_drug_name(extracted)
    ground_truth = normalize_drug_name(ground_truth)

    if not extracted or not ground_truth:
        return False, 0.0

    if not compare_strengths(extracted, ground_truth):
        return False, 0.0

    score = fuzz.token_sort_ratio(extracted, ground_truth)

    return score >= threshold, score
