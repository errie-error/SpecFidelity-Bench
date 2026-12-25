"""Offline comparison of archived batches under alternative card tables."""
from collections import Counter
from dataclasses import asdict

from .engine import Studio
from .model import Job


def decode(records):
    """Materialize and check a batch before passing it to a studio."""
    jobs = []
    for index, record in enumerate(records):
        try:
            jobs.append(Job(**record))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"job {index}: {exc}") from exc
    return jobs


def replay(records, rows, config=None):
    jobs = decode(records)
    studio = Studio(rows, config)
    outcomes = studio.run(jobs)
    teams = sorted({job.team for job in jobs})
    return {
        "jobs": [asdict(job) for job in jobs],
        "events": outcomes,
        "reports": {team: studio.report(team) for team in teams},
    }


def transitions(before, after):
    """Compare outcomes by batch position, including repeated tickets."""
    if before["jobs"] != after["jobs"]:
        raise ValueError("different batches")
    changes = Counter()
    for left, right in zip(before["events"], after["events"], strict=True):
        old = (left["allowed"], left["reason"])
        new = (right["allowed"], right["reason"])
        if old != new:
            changes[old, new] += 1
    return dict(changes)
