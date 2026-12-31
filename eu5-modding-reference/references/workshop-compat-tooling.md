# Workshop Compat Tooling Reference

## Local Copies

The Roguelike Universalis compat tooling is copied to:
- `~/eu5-modding-ref/tools/additive_compat.py` - additive compat generator
- `~/eu5-modding-ref/tools/gen_patches.py` - full compat patch generator
- `~/eu5-modding-ref/patches/README.md` - patch documentation

Original archive layout:
`<workspace>/steam-workshop-3599735023/`

## Architecture Summary

The RL compat system demonstrates two patterns for Paradox mod compatibility:

### Pattern 1: Additive Compat (additive_compat.py)
**Use case**: Mod A needs a marker on every advance from Mod B, without changing
Mod B's gameplay.

**How it works**:
1. Parse Mod B's advance files to get all advance names
2. Generate `TRY_INJECT:<name> = { marker = value }` for each
3. Ship as a new file with `zz_` prefix (loads last)
4. `TRY_` prefix means no errors if target is absent

**Output**: Per-mod + merged compat mods with metadata.json

### Pattern 2: Full Conversion (gen_patches.py)
**Use case**: Mod A's mechanic requires rewriting Mod B's generated files
(advances, scripted effects, events, modifiers, localization).

**How it works**:
1. Parse Mod B's advances
2. Extend RL's generated files (rl_advances.txt, rl_rand_se, rl_events.1)
3. Shared number space: new advances get indices 2566+ (base has 0-2565)
4. Ship as FULL REPLACEMENTS for name-keyed files (scripted effects, events)
5. Ship as NEW FILES for unique-name-keyed files (advances, modifiers, loc)

**Key constraint**: Scripted effects and events are name-keyed, not mergeable.
Any extension must be a full replacement preserving base content byte-for-byte.

## Key Implementation Details

### advance_parser.py (from RL mod)
Located at: `extracted/3769273432/scripts/advance_parser.py`

Parses EU5 advance files. Used by both tools. Imports:
```python
sys.path.insert(0, str(SCRIPTS))
import advance_parser as ap
```

Functions used:
- `ap.parse_advances_from_text(text, result)` - parse advances
- `ap.ParseResult()` - result container
- `ap._find_top_level_blocks(text)` - find top-level blocks

### INJECT Block Detection
Regex for finding INJECT blocks in advance files:
```python
inj_pat = re.compile(
    r"(?:TRY_)?(?:INJECT_OR_|REPLACE_OR_)?(?:TRY_)?INJECT"
    r"\s*:\s*([A-Za-z0-9_]+)\s*=\s*\{"
)
```

### Unlock Routing
When a mod INJECTs `unlock_*` lines onto an existing advance, those unlocks
must also be routed into RL's `dummy_<advance>` block so the roguelite pick
grants them. This is because RL's stripped advances no longer carry unlocks.

### Metadata Generation
Each compat mod needs metadata.json with:
- Internal mod ID (not workshop folder number)
- Dependencies on RL + covered mod
- UTF-8 BOM encoding

### File Encoding
All generated files use UTF-8 with BOM (`encoding="utf-8-sig"`).

### Filename Convention
`zz_rl_compat_<slug>.txt` - `zz_` prefix ensures ASCII-order loading after
all other advance files, which INJECT requires.

## Installed Workshop Mods

Extracted at: `<workspace>/steam-workshop-3599735023/extracted/`

| Workshop ID | Mod Name | Internal ID |
|---|---|---|
| 3599735023 | The Idea Variation 2 | Idea_Variation_2 |
| 3632508634 | Revised Ages | local.revised_ages |
| 3668193813 | National Destinies | trin.national_destinies |
| 3723480261 | Bureaucracies For Everyone | bureaucracies.for.everyone |
| 3728969190 | Just Cheese | moveably.cheese |
| 3730619029 | Just Spices | moveably.spices |
| 3735586881 | Automatic Integration | AutomaticIntegration_local |
| 3736761633 | Just Soap | moveably.soap |
| 3739246567 | Just Meat | moveably.bacon |
| 3745661335 | Just Brass | moveably.brass |
| 3769273432 | Roguelike Universalis | zurc.roguelike_universalis |

## Practical Notes

- Workshop zips bundle multiple mods by subscription ID
- `replace_paths` in metadata REPLACES entire folders - avoid for compat
- The `scripts/` folder in a mod may contain parsers/generators worth reusing
- Always check `.metadata/metadata.json` with `utf-8-sig` encoding
- The merged patch covers all mods at once; individual patches for single mods
- Load order: base mod -> covered mods -> compat patch (zz_ prefix)
