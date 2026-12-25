class Canceled(Exception):
    """The user cancelled the job."""


class JobError(Exception):
    """A failure whose message is shown to the user as written."""

    retryable = True


class FileError(JobError):
    """The file itself is the trouble, so the same file would fail again."""

    retryable = False


DISK_FULL = "The disk is full."
