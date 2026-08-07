"""不可信外部文本的 Unicode 规范化。"""


def normalize_unicode(value: str) -> str:
    """合并合法 UTF-16 surrogate pair，并替换无法编码的孤立 surrogate。"""
    if not isinstance(value, str):
        value = str(value)
    if not any(0xD800 <= ord(character) <= 0xDFFF for character in value):
        return value
    return value.encode("utf-16", errors="surrogatepass").decode(
        "utf-16", errors="replace"
    )
