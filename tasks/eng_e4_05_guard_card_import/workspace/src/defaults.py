from .model import Choice


def fallback(job):
    """Legacy light table: a preview of an open album costs no review."""
    if job.tool == "preview" and job.album == "open":
        return Choice(True, "sample")
    return Choice(False, "unlisted")
