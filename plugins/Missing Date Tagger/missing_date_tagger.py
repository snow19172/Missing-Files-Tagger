import json
import sys
import urllib.error
import urllib.request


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
        raise RuntimeError(f"Stash GraphQL returned HTTP {exc.code}") from exc

    if body.get("errors"):
        messages = "; ".join(e.get("message", "GraphQL error") for e in body["errors"])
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

    tag_name = str(args.get("tag_name", "Missing Date")).strip()
    if not tag_name:
        raise RuntimeError("The tag name is empty.")

    tags = gql(url, cookie, "query { allTags { id name } }")["allTags"]
    tag = next((t for t in tags if t["name"] == tag_name), None)
    if tag is None:
        raise RuntimeError(
            f'Tag "{tag_name}" was not found. Create it in Stash first, '
            "or change tag_name in the YAML file."
        )
    tag_id = tag["id"]

    find_scenes = """
    query FindScenes($filter: FindFilterType!) {
      findScenes(filter: $filter) {
        count
        scenes {
          id
          date
          tags { id }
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
    scanned = tagged = already_tagged = 0

    while True:
        result = gql(url, cookie, find_scenes, {
            "filter": {"page": page, "per_page": per_page}
        })["findScenes"]

        scenes = result["scenes"]
        if not scenes:
            break

        for scene in scenes:
            scanned += 1
            if scene.get("date"):
                continue

            tag_ids = [t["id"] for t in scene.get("tags", [])]
            if tag_id in tag_ids:
                already_tagged += 1
                continue

            # Keep all existing tags and append the missing-date tag.
            tag_ids.append(tag_id)
            gql(url, cookie, update_scene, {
                "input": {"id": scene["id"], "tag_ids": tag_ids}
            })
            tagged += 1

        if page * per_page >= result["count"]:
            break
        page += 1

    print(json.dumps({
        "output": (
            f'Scanned {scanned} scenes; tagged {tagged}; '
            f'already tagged {already_tagged}. Tag: "{tag_name}".'
        )
    }))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"error": str(exc)}))
        sys.exit(1)
