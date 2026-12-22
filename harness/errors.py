"""The one exception a command raises for a problem the caller can fix."""


class HarnessError(Exception):
    def __init__(self, message, fix=None):
        super().__init__(message)
        self.message = message
        self.fix = fix
