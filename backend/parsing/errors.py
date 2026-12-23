"""Every way parsing can stop. Messages are shown to the user."""


class ParseFailed(Exception):
    """The file can't become an invoice at all (no rows, an unusable map, several invoices)."""

    def __init__(self, message, details=()):
        super().__init__(message)
        self.message = message
        self.details = list(details)


class GeminiUnavailable(Exception):
    """Gemini couldn't be reached, timed out, or didn't answer with a map."""


class MalformedDraft(Exception):
    """A draft sent to save isn't shaped like one. Only a hand-made request does this."""


class BadValue(Exception):
    """One cell's text can't be read as the value it should be."""
