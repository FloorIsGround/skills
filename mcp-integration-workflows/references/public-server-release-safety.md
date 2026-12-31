# Public MCP release safety

Use when preparing an MCP server for public source/package distribution or HTTP exposure. These are acceptance procedures, not a claim that a particular server has passed them.

## 1. Inventory the two disclosure surfaces

Inspect the registered handlers separately from the filesystem/build inputs. A server can have no arbitrary-file tool while its source archive contains private files.

Enumerate actual filenames before documenting sensitive artifacts; do not infer a receipt's name from its purpose or an earlier directory layout. Summarize receipt field names and counts without dumping private filenames or contents into review prompts. Inventory:

- Application source, portable scripts, selected documentation and public fixtures.
- Private knowledge, preservation/migration receipts and internal verification records.
- Runtime caches, logs, environment/credential files and virtual environments.
- Repository history, source-export selection, archive rules and container build context.

Explain a conditional finding as **condition -> disclosure mechanism -> exposed information**. Distinguish metadata such as paths, research filenames, sizes and hashes from note contents or credentials. Hashes do not anonymize an inventory: someone holding a candidate file can compare its hash. Do not call a packaging concern a demonstrated remote file-read exploit.

## 2. Preserve private inputs and isolate implementation

Record private preservation hashes locally, then use an explicit code/public-fixture selection for the implementation checkout. Do not copy the entire development directory and rely on later deletion. Keep private preservation records outside public artifacts and model review packets.

Resolve imports and the interpreter inside the actual isolated checkout before accepting tests. Do not copy private notes into a clean checkout merely to satisfy a path-dependent test: keep private integrity assertions in an operator-local check and preserve their full behavior when the relevant records are present. Recheck original preservation hashes after integration.

## 3. Define distribution boundaries before building

Use explicit public-file allowlists for each distribution format. Verify wheel and source-distribution configuration independently; a safe wheel does not imply a safe sdist. A source repository/export and a container build context need separate selection rules too.

Keep `.gitignore` as defense in depth, not as the boundary. It does not remove tracked/history contents, prevent forced additions, control arbitrary archives or constrain Docker `COPY .`. Preserve private receipts locally instead of deleting or redacting them to make a release look clean.

Do not invent a project license or infer redistribution permission from public availability of upstream observations.

## 4. Validate the inspector, then inspect the real artifacts

Exercise an artifact inspector against controlled positive and negative inputs: a matching runtime, a changed runtime module, a forbidden private directory, a migration receipt, an environment file, an internal verification record and an unsafe archive path. Require every intended artifact type. Label these as **inspector self-tests**, never as a release audit.

After final source freezes, inspect the actual built artifacts:

1. List every archive member using `zipfile.ZipFile` for wheels and `tarfile.open` for source archives. Reject unsafe paths, duplicate members and unexpected non-regular entries before extraction.
2. Compare members against the approved public-file policy. Scan their actual bytes for private local-layout/inventory markers without printing sensitive matches.
3. Map packaged runtime modules back to the reviewed source and compare SHA-256 hashes and complete module sets. This detects a stale wheel even when its version and filename did not change.
4. Extract/install only after archive checks and run the public suite without private notes or receipts. Verify import origins so a passing run cannot silently use the development checkout.
5. Rebuild and repeat after changes to source, documentation or packaging inputs. Bind the acceptance report to final source and artifact hashes.

A clean source-tree scan, an inspector self-test and a package membership audit establish different things. Report which actually ran; do not promote a planned build or unchecked artifact into verified release safety.

## 5. Keep deployment acceptance separate

Choose anonymous versus restricted HTTP access explicitly. Public-data retrieval does not automatically require OAuth, but read-only tools still need admission, body/connection/time budgets and upstream pacing. Verify the installed SDK's actual safeguards rather than reporting assumed gaps.

Review Host/Origin policy and the exact proxy/client-identity boundary. Do not trust caller-supplied forwarding headers by default. With forwarding disabled behind a proxy, a per-address quota groups users under that proxy; it is not per-end-user isolation.

Separate public and personal cache/cooldown state when public traffic would otherwise affect private research. Review cache-hit/age/observation diagnostics as activity metadata, and do not promise that suppressing them eliminates network timing inference.

Serve only the intended MCP routes; do not make the development directory a static document root. A reviewed package, local HTTP smoke test or authorization to fix findings does not authorize publication, proxy changes, client registration or service deployment.
