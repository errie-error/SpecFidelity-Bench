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
    result = {
        "closed": stream.closed,
        "archived": [[format_point(p) for p in batch] for batch in stored],
        "pending": [format_point(p) for p in stream.pending()],
    }

    if config.window:
        result["windows"] = []
        for item in stream.archive.summaries():
            item["name"] = config.prefix + item["name"]
            for field in ("last", "mean"):
                item[field] = round(item[field], config.precision)
            result["windows"].append(item)
    if config.lateness:
        result["updates"] = stream.archive.publications()
        for update in result["updates"]:
            update["events"] = [format_point(point) for point in update["events"]]
    return result


def render(stream):
    return json.dumps(export(stream), ensure_ascii=False, sort_keys=True)
