class EnvConfigError(Exception):
    """Raised when required environment configuration is missing or invalid."""

    def __init__(self, missing: list[str]):
        msg = f"Missing required environment variables: {', '.join(missing)}"
        super().__init__(msg)
        self.missing = missing
