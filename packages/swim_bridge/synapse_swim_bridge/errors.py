"""What the bridge refuses, by name. No text here holds a credential or payload content."""


class _Named(Exception):
    def __init__(self, code: str, text: str) -> None:
        super().__init__(f"{code}: {text}")
        self.code = code
        self.text = text


class ConfigRefused(_Named, ValueError):
    """The configuration, or a file it names, cannot be used. Nothing was connected."""


class LinkFailed(_Named):
    """The connection, its security or the link was refused, broken or timed out."""


class PayloadRefused(_Named, ValueError):
    """One message cannot be translated here. It is rejected and the bridge goes on."""


class HandoverFailed(_Named):
    """The caller did not take a record. Its message is released and the bridge stops."""
