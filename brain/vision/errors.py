class VisionError(Exception):
    def __init__(self, message: str, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


class VisionInputError(VisionError):
    """Bad image or request. Never retried."""


class VisionProviderError(VisionError):
    """Provider failed. Retryable if flagged."""