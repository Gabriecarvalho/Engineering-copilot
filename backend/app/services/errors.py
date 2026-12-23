class ResourceNotFoundError(Exception):
    pass


class ResourceConflictError(Exception):
    pass


class InvalidUploadError(Exception):
    pass


class UploadTooLargeError(Exception):
    pass


class DocumentProcessingError(Exception):
    pass
