# Private Hub staging and verified release

## Preflight

- Read the reviewed bundle manifest, loading-check receipt and proposed upload script. Confirm exclusions, exact filename set, per-file SHA256 and configuration/split counts before adapting visibility.
- Check `hf auth whoami`, then run Hub API code using the existing project environment: `uv run --no-project --offline /verified/project/.venv/bin/python script.py`. The CLI account check does not prove a different Python interpreter has the same dependencies or authentication; also check `HfApi().whoami()['name']` inside the uploader.
- Inspect `api.dataset_info(repo_id)` and `api.list_repo_files(repo_id, repo_type='dataset')`. Catch `RepositoryNotFoundError` only for the absent-repository path; do not interpret network or permission failures as permission to create or overwrite.
- For a fresh reviewed upload, refuse an existing repository unless its contents and update scope were separately reviewed. A failed upload may leave an empty private repository, so inspect it before any retry rather than blindly rerunning creation.

## Minimal commit path

Use `HfApi`, `CommitOperationAdd`, and `hf_hub_download` from `huggingface_hub`:

```python
api = HfApi()
# Prior steps verified account, absence, allowlist and local byte hashes.
api.create_repo(repo_id=repo_id, repo_type='dataset', private=True, exist_ok=False)
info = api.dataset_info(repo_id)
assert info.private is True
initial_files = set(api.list_repo_files(repo_id, repo_type='dataset', revision=info.sha))
assert initial_files <= {'.gitattributes'}
commit = api.create_commit(
    repo_id=repo_id,
    repo_type='dataset',
    parent_commit=info.sha,
    operations=[CommitOperationAdd(path_in_repo=name, path_or_fileobj=str(bundle/name))
                for name in sorted(expected_hashes)],
    commit_message='Upload reviewed dataset for private review',
)
```

Preserve the service-generated `.gitattributes`; distinguish it from the dataset allowlist when comparing the remote inventory. Do not delete unrelated files to make an inventory assertion pass. Rehash the local files immediately before submission, because an old pass receipt does not establish unchanged bytes.

## Readback

1. Fetch authenticated `dataset_info(repo_id, revision='main')`; require `private is True` and `sha == commit.oid`.
2. Require the commit's repository files to equal the reviewed allowlist plus the observed service-generated files.
3. For each reviewed filename, call `hf_hub_download(repo_id=repo_id, repo_type='dataset', filename=name, revision=commit.oid, local_dir=scratch_cache, force_download=True)`; hash the downloaded bytes and require equality with the reviewed SHA256. Pinning the commit prevents a later HEAD change from altering the evidence being checked.
4. Call `HfApi(token=False).dataset_info(repo_id)` separately. For a private repository, `RepositoryNotFoundError` is the expected anonymous denial; other failures are inconclusive, and anonymous success is a privacy failure. Combine this with authenticated visibility verification, not with anonymous denial alone.
5. Reread authenticated HEAD and private status after the downloads. Save repository URL, commit SHA/URL, verified per-file hashes/sizes, retained split counts and anonymous-denial outcome in a distinct upload receipt. Leave prior review evidence intact.

Byte-identical remote readback preserves the earlier local loading evidence. If the bundle or card changes, rerun the relevant schema/config loading checks in a fresh namespace before uploading the changed version. Private staging does not resolve redistribution licensing for a later public release.

## Completion report

Give a clickable dataset review link, state private visibility and exact-file verification, mention retained exclusions, and leave publication to the user when requested. Do not claim the public dataset or benchmark page was updated as part of private staging.
