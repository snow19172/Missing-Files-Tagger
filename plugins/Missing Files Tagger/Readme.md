# Missing Files Tagger Plugin for [Stash](https://github.com/stashapp/stash)

**Version**: 1.0

A Stash plugin that checks scene file paths and applies a **Missing Files** tag when one or more files are unavailable.

## What it does

- Checks each scene’s file paths for files that are missing from disk.
- Adds the `Missing File` tag if a scene has no files or any file path does not exist.
- Removes the tag when all of a scene’s files are found.
- Preserves the scene’s other tags.

## Requirements

- A working Stash installation with plugin support.
- Python and the `stashapp-tools` package available to the plugin environment.
- Access to the same media paths Stash uses. In Docker, ensure those paths are mounted and visible to the plugin.

## Installation

1. Create a `missingFilesTagger` folder in your Stash plugins directory.
2. Put `Missing Files Tagger.yml` and `missingFilesTagger.py` in that folder.
3. Reload plugins in Stash.
4. Run **Scan scenes for missing files** from **Settings → Tasks → Plugin Tasks**.

## Configuration

The tag name is set near the top of `missingFilesTagger.py`:
Tag customatization setting directly in Stash is a wip.

## Changelog

### v1.0.0
    - Enhance progress logging and error handling in Missing Files Tagger
    - Fix tag name consistency and update documentation for Missing Files Tagger

## License

AGPL-3.0 License - See [LICENSE](LICENSE) file