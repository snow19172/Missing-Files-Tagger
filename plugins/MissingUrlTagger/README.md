# Missing URL Tagger

A Stash plugin task that finds scenes and images without a URL and adds a tag to each. Existing tags are preserved.

## Features

- Checks scenes and images for missing URLs.
- Creates the configured tags if they don’t already exist.
- Preserves each item’s existing tags when updating it.
- Defaults to dry-run mode so you can review what would be tagged first.

## Requirements

- Stash
- Python 3
- [`stashapp-tools`](https://github.com/stashapp/stashapp-tools) installed in the Python environment used to run the plugin

## Installation

1. Create a folder named `missingUrlTagger` in your Stash plugins directory.
2. Save `missingUrlTagger.yml` and `missing_url_tagger.py` in that folder.
3. Install `stashapp-tools` in the Python environment Stash uses.
4. Reload plugins in Stash.

## Configuration

Edit the tag names near the top of `missing_url_tagger.py`:

```python
SCENE\_TAG = "Missing URL - Scene"
IMAGE\_TAG = "Missing URL - Image"

## License

AGPL-3.0 License - See [LICENSE](LICENSE) file
