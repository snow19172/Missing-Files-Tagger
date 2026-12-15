import json
import sys

import stashapi.log as log
from stashapi.stashapp import StashInterface

# Change these to the tag names you want.
SCENE_TAG = "Missing URL - Scene"
IMAGE_TAG = "Missing URL - Image"
PAGE_SIZE = 100


def gql(stash, query, variables=None):
    return stash.call_GQL(query, variables or {})


def all_records(stash, query, result_key, records_key):
    """Fetch all pages of a findScenes/findImages/findTags query."""
    records = []
    page = 1

    while True:
        result = gql(stash, query, {
            "filter": {"per_page": PAGE_SIZE, "page": page}
        })[result_key]

        batch = result[records_key] or []
        records.extend(batch)

        if not batch or len(records) >= result["count"]:
            break
        page += 1

    return records


def get_or_create_tag(stash, tag_name):
    tags_query = """
    query FindTags($filter: FindFilterType) {
      findTags(filter: $filter) {
        count
        tags { id name }
      }
    }
    """
    for tag in all_records(stash, tags_query, "findTags", "tags"):
        if tag["name"].casefold() == tag_name.casefold():
            return str(tag["id"])

    create_query = """
    mutation CreateTag($input: TagCreateInput!) {
      tagCreate(input: $input) { id name }
    }
    """
    created = gql(stash, create_query, {
        "input": {"name": tag_name}
    })["tagCreate"]
    log.info(f'Created tag "{tag_name}"')
    return str(created["id"])


def missing_url(urls):
    # Treat absent, empty, or whitespace-only URL entries as missing.
    return not any(isinstance(url, str) and url.strip() for url in (urls or []))


def tag_records(stash, records, mutation_name, tag_id, dry_run):
    update_query = f"""
    mutation UpdateItem($input: {mutation_name}Input!) {{
      {mutation_name}(input: $input) {{ id }}
    }}
    """

    changed = 0
    for record in records:
        if not missing_url(record.get("urls")):
            continue

        existing_ids = [str(tag["id"]) for tag in (record.get("tags") or [])]
        if tag_id in existing_ids:
            continue

        if dry_run:
            log.info(f'[DRY RUN] Would tag {mutation_name} {record["id"]}')
        else:
            # Include current tags so the update does not replace them.
            gql(stash, update_query, {
                "input": {
                    "id": str(record["id"]),
                    "tag_ids": existing_ids + [tag_id],
                }
            })
            log.info(f'Tagged {mutation_name} {record["id"]}')

        changed += 1

    return changed


def main():
    plugin_input = json.loads(sys.stdin.read())
    stash = StashInterface(plugin_input["server_connection"])

    args = plugin_input.get("args") or {}
    dry_run = str(args.get("dry_run", "true")).lower() not in ("false", "0", "no")

    scenes_query = """
    query FindScenes($filter: FindFilterType) {
      findScenes(filter: $filter) {
        count
        scenes { id urls tags { id } }
      }
    }
    """
    images_query = """
    query FindImages($filter: FindFilterType) {
      findImages(filter: $filter) {
        count
        images { id urls tags { id } }
      }
    }
    """

    scenes = all_records(stash, scenes_query, "findScenes", "scenes")
    images = all_records(stash, images_query, "findImages", "images")

    scene_tag_id = get_or_create_tag(stash, SCENE_TAG)
    image_tag_id = get_or_create_tag(stash, IMAGE_TAG)

    scene_count = tag_records(
        stash, scenes, "sceneUpdate", scene_tag_id, dry_run
    )
    image_count = tag_records(
        stash, images, "imageUpdate", image_tag_id, dry_run
    )

    mode = "Dry run" if dry_run else "Updated"
    log.info(f"{mode}: {scene_count} scene(s), {image_count} image(s).")


if __name__ == "__main__":
    main()
