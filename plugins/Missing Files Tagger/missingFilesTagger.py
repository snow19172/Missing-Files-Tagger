import json
import os
import sys
import urllib.error
import urllib.request


def debug(message):
    print(f"[Missing Files Tagger] {message}", file=sys.stderr, flush=True)


def gql(url, cookie, query, variables=None):
    payload = json.dumps({
        "query": query,
        "variables": variables or {},
    }).encode("utf-8")

    headers = {"Content-Type": "application/json"}
    if cookie:
        headers["Cookie"] = cookie

    request = urllib.request.Request(url, data=payload, headers=headers)

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Stash GraphQL returned HTTP {exc.code}: {detail}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not connect to Stash GraphQL: {exc}") from exc

    if body.get("errors"):
        messages = "; ".join(
            error.get("message", "GraphQL error")
            for error in body["errors"]
        )
        raise RuntimeError(messages)

    return body["data"]


def main():
    task_input = json.load(sys.stdin)
    connection = task_input["server_connection"]
    args = task_input.get("args", {})

    scheme = connection.get("Scheme", "http")
    port = connection.get("Port", 9999)
    url = f"{scheme}://127.0.0.1:{port}/graphql"

    session = connection.get("SessionCookie") or {}
    cookie = ""
    if session.get("Name") and session.get("Value"):
        cookie = f'{session["Name"]}={session["Value"]}'

    tag_name = str(args.get("tag_name", "Missing Files")).strip()
    if not tag_name:
        raise RuntimeError("The tag name is empty.")

    debug(f'Starting scan. Tag: "{tag_name}".')

    tags = gql(url, cookie, "query { allTags { id name } }")["allTags"]
    tag = next((item for item in tags if item["name"] == tag_name), None)

    if tag is None:
        raise RuntimeError(
            f'Tag "{tag_name}" was not found. Create it in Stash first, '
            "or change tag_name in the plugin task configuration."
        )

    tag_id = str(tag["id"])
    debug(f'Found tag "{tag_name}" (ID {tag_id}).')

    find_scenes = """
    query FindScenes($filter: FindFilterType!) {
      findScenes(filter: $filter) {
        count
        scenes {
          id
          files {
            path
          }
          tags {
            id
          }
        }
      }
    }
    """

    update_scene = """
    mutation UpdateScene($input: SceneUpdateInput!) {
      sceneUpdate(input: $input) {
        id
      }
    }
    """

    page = 1
    per_page = 100
    scanned = tagged = untagged = unchanged = 0

    while True:
        result = gql(url, cookie, find_scenes, {
            "filter": {
                "page": page,
                "per_page": per_page,
            }
        })["findScenes"]

        scenes = result["scenes"]
        total = result["count"]

        if not scenes:
            break

        debug(
            f"Scanning page {page}; received {len(scenes)} scenes "
            f"(reported total: {total})."
        )

        for scene in scenes:
            scanned += 1
            files = scene.get("files") or []

            missing = (
                not files
                or any(
                    not os.path.exists(file.get("path", ""))
                    for file in files
                )
            )

            tag_ids = [str(item["id"]) for item in scene.get("tags", [])]
            has_tag = tag_id in tag_ids

            if missing and not has_tag:
                tag_ids.append(tag_id)
                gql(url, cookie, update_scene, {
                    "input": {
                        "id": scene["id"],
                        "tag_ids": tag_ids,
                    }
                })
                tagged += 1
                debug(f"Scene {scene['id']}: added missing-files tag.")
            elif not missing and has_tag:
                tag_ids = [item for item in tag_ids if item != tag_id]
                gql(url, cookie, update_scene, {
                    "input": {
                        "id": scene["id"],
                        "tag_ids": tag_ids,
                    }
                })
                untagged += 1
                debug(f"Scene {scene['id']}: removed missing-files tag.")
            else:
                unchanged += 1

        debug(
            f"Progress: scanned {scanned}/{total}; tagged {tagged}; "
            f"untagged {untagged}; unchanged {unchanged}."
        )

        if page * per_page >= total:
            break
        page += 1

    summary = (
        f"Scanned {scanned} scenes; tagged {tagged}; "
        f"tag removed from {untagged}; unchanged {unchanged}. "
        f'Tag: "{tag_name}".'
    )

    debug(f"Finished. {summary}")
    print(json.dumps({"output": summary}))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        debug(f"ERROR: {exc}")
        print(json.dumps({"error": str(exc)}))
        sys.exit(1)
