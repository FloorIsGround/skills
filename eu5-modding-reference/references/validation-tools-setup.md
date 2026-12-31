# Validation Tools for EU5 Mods

## CWTools CLI (Partial EU5 Support)

### Installation (Linux)

First run `cwtools --help` (or `~/.dotnet/tools/cwtools --help`) and read the
reported **app host version** when it fails. Install that matching .NET runtime;
do not blindly install the old .NET Core 3.0 runtime. For example, a recent global CWTools tool on Linux Mint reports app host `8.0.30` and
requires a .NET 8 runtime.

```bash
# Install the runtime matching the tool's reported host major version.
curl -sSL https://dot.net/v1/dotnet-install.sh -o /tmp/dotnet-install.sh
chmod +x /tmp/dotnet-install.sh
/tmp/dotnet-install.sh --channel 8.0 --runtime dotnet --install-dir "$HOME/.dotnet"

export DOTNET_ROOT="$HOME/.dotnet"
export PATH="$DOTNET_ROOT:$DOTNET_ROOT/tools:$PATH"

# Install the tool only if it is not already present.
dotnet tool install --global CWTools.CLI
```

If an older pinned CWTools build reports a 3.x host, install that matching
runtime instead. `DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1` may still be needed
on systems without ICU.

### Usage

```bash
# Basic validation (EU4 mode - partial EU5 support)
cd ~/.steam/debian-installation/steamapps/common/Europa\ Universalis\ V/game
cwtools --game eu4 --scope all validate all

# With EU5 config (from kaiser-chris/cwtools-eu5-config)
cwtools --game custom --rulespath /path/to/cwtools-eu5-config validate all

# Filter by mod name
cwtools --game eu4 --modfilter my_mod validate errors
```

### Limitations

1. **EU5 config is for VSCode extension**, not CLI
   - The kaiser-chris/cwtools-eu5-config repo is designed for the CWTools VSCode extension
   - CLI has partial support but many EU5-specific features show as "Unexpected scope" warnings

2. **Requires .NET Core 3.0** (not 8.0)
   - CWTools CLI is built for .NET Core 3.0
   - Install both SDK and runtime for full compatibility

3. **ICU requirement**
   - Must set `DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1` on some Linux systems
   - Otherwise crashes with ICU package not found error

### What It Catches

- Basic syntax errors (mismatched braces, quotes)
- Missing references (if using full config)
- Type mismatches (if using full config)
- Localization key issues

### What It Doesn't Catch (EU5-specific)

- EU5-specific scope types (character, pop, situation, etc.)
- EU5-specific triggers/effects
- Institution/advance cross-references
- Custom modifier types

## Python Validator (Recommended for EU5)

### Location

`scripts/eu5_mod_validator.py` in mod directory

### Usage

```bash
cd ~/eu5-mods/indigenous_advancement
python3 scripts/eu5_mod_validator.py .
```

### What It Checks

1. **metadata.json** - Valid JSON, required fields present
2. **Script files (.txt)** - Mismatched braces, unclosed strings
3. **Localization files (.yml)** - Proper format, key naming

### Limitations

- Basic syntax only (no semantic validation)
- Doesn't check cross-references
- Doesn't validate against vanilla game data

### Enhancements Needed

- Check localization keys referenced in scripts exist
- Validate vanilla references (unit templates, building categories)
- Check file path structure matches EU5 conventions

## VSCode + CWTools Extension (Best Option)

### Setup

1. Install VSCode
2. Install CWTools extension
3. Clone EU5 config:
   ```bash
   git clone https://github.com/kaiser-chris/cwtools-eu5-config.git
   ```
4. In VSCode settings:
   - `cwtools.rules_version`: "manual"
   - `cwtools.rules_folder`: path to cwtools-eu5-config

### Benefits

- Real-time validation while editing
- Full EU5 support (scopes, triggers, effects)
- Auto-complete for vanilla references
- Hover documentation

### Limitations

- Requires VSCode (not CLI)
- Not scriptable for CI/CD

## Recommended Workflow

1. **Development**: Use VSCode + CWTools extension for real-time validation
2. **Pre-commit**: Run Python validator for basic syntax check
3. **CI/CD**: Use CWTools CLI (with known limitations) or custom Python scripts
4. **Final test**: Load mod in-game with debug mode

## Common Validation Errors

### Mismatched Braces

```
american_metalworking = {
    allow = {
        has_embraced_institution = institution:american_trade_network
    # Missing closing brace
}
```

Fix: Ensure every `{` has a matching `}`

### Unclosed Strings

```
american_metalworking_desc: "Indigenous peoples of the Americas"
```

Fix: Ensure all strings have opening and closing quotes

### Missing Localization Keys

Script references `american_metalworking` but localization file doesn't have it.

Fix: Add localization entry:
```
american_metalworking: "American Metalworking"
american_metalworking_desc: "Description..."
```

### Invalid Vanilla References

```
copy_from = a_nonexistent_unit_template
```

Fix: Check vanilla unit_types folder for valid template names

## Testing in Game

### Enable Debug Mode

Add `-debug_mode` to Steam launch options.

### Console Commands

```
# Add institution progress to one owned location
add_institution_progress american_trade_network cahokia 100

# Repeat with other internal location keys until the institution is embraceable,
# then embrace through the Institutions UI.

# Set tech level
tech 5

# Switch country
tag CHK  # Cahokia

# Add money
cash 100000

# Reload mod files
reload_all
```

### Check Error Log

Location: `Documents/Paradox Interactive/Europa Universalis V/logs/error.log`

Common errors:
- `Could not find [key]` - missing localization
- `Unknown identifier` - typo in script
- `Could not locate file` - wrong file path
- `Duplicate definition` - name already used
