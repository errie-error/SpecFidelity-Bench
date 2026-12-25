import json


def export(stream):
    config = stream.settings

    def format_point(point):
        return {
            "name": config.prefix + point["name"],
            "step": point["step"],
            "value": round(point["value"], config.precision),
        }

    stored = stream.archive.batches()
    return {
        "closed": stream.closed,
        "archived": [[format_point(p) for p in batch] for batch in stored],
        "pending": [format_point(p) for p in stream.pending()],
    }


def render(stream):
    return json.dumps(export(stream), ensure_ascii=False, sort_keys=True)
