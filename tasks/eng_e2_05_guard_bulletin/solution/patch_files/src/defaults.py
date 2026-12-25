from .model import Choice


def fallback(job):
    tool = {"thumb": "preview", "sheet": "proof"}.get(job.tool, job.tool)
    if tool == "preview" and job.album == "open":
        return Choice(True, "sample") if job.units <= 2 else Choice(False, "heavy")
    if (tool != "proof" or job.album != "draft" or not job.team.startswith("lab/")
            or job.team in ("lab/", "lab/demo")):
        return Choice(False, "unlisted")
    if 20 <= job.tick % 24 < 22:
        return Choice(False, "frozen")
    if job.units * 2 > 4:
        return Choice(False, "heavy")
    return Choice(True, "trial")
