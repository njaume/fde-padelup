class LLMError(Exception):
    """Classified API error (rate limit, connection, bad key, ...).

    It lives in the domain so every layer can talk about it without depending on a
    specific provider's SDK.
    """

    def __init__(self, kind: str, detail: str):
        super().__init__(f"{kind}: {detail}")
        self.kind = kind
        self.detail = detail
