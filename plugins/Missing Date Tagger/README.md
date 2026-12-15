# Missing Date Tagger

A Stash plugin task that scans your scenes and adds a tag to every scene with no date. It keeps existing tags and skips scenes that already have the selected tag.

## Requirements

- Stash with external plugin support
- Python 3 available to Stash
- A tag created in Stash for marking scenes with missing dates

## Installation

1. Create a plugin folder named `missingDateTagger` in your Stash plugins directory.
2. Place these files in that folder:
   - `missingDateTagger.yml`
   - `missing_date_tagger.py`
3. In Stash, reload plugins.
4. Create the tag you want to use, if it does not already exist. The default tag name is `Missing Date`.

If Stash cannot find `python`, edit `missingDateTagger.yml` and change the executable to `python3` or to the full path to your Python executable:

```yaml
exec:
  - python3
  - "{pluginDir}/missing_date_tagger.py"
```

## Usage

Run **Tag Scenes Missing Dates** from **Settings → Tasks → Plugin Tasks**.

The task scans the scene library and adds the configured tag to scenes whose date is empty. You can run it again safely: scenes that already have the tag are skipped.

## Configuration

The default tag name is set in `missingDateTagger.yml`:

```yaml
defaultArgs:
  tag_name: "Missing Date"
```

Change `Missing Date` to the exact name of an existing Stash tag. The task reports an error if it cannot find that tag.

## Behavior

- Only scenes without a date are tagged.
- Existing scene tags are preserved.
- Scenes already carrying the selected tag are skipped.
- The task is manual; it does not automatically tag scenes when they are added or edited.

## License

AGPL-3.0 License - See [LICENSE](LICENSE) file