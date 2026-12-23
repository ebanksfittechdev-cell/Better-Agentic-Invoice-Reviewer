"""Spreadsheet-style column letters: how Gemini, and the user, refer to columns."""


def column_letter(index):
    """0 -> "A", 25 -> "Z", 26 -> "AA"."""
    name, index = "", index + 1
    while index:
        index, rem = divmod(index - 1, 26)
        name = chr(ord("A") + rem) + name
    return name


def column_index(letter):
    """"A" -> 0, "AA" -> 26. None if it isn't a column letter."""
    letter = (letter or "").strip().upper()
    if not (letter.isascii() and letter.isalpha()):
        return None
    index = 0
    for ch in letter:
        index = index * 26 + ord(ch) - ord("A") + 1
    return index - 1
