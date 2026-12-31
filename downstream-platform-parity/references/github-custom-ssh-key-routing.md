# GitHub SSH with a Custom-Named Key

Use this when a public key is registered with GitHub but `git@github.com: Permission denied (publickey)` persists.

## Why it happens

Registering the public key server-side is only half of SSH authentication. The local client must offer the matching private key. OpenSSH automatically tries conventional filenames such as `~/.ssh/id_ed25519`, but it may not try a custom name. A key may also be scoped to another host in `~/.ssh/config`, while `ssh-agent` has no identities.

An HTTPS remote is a separate authentication path: it normally requires a personal access token or credential manager, not an SSH key.

## Diagnosis

1. Confirm the remote and branch:
   ```bash
   git remote -v
   git status --short --branch
   ```
2. Check agent identities:
   ```bash
   ssh-add -l
   ```
3. Test default GitHub SSH routing:
   ```bash
   ssh -T -o BatchMode=yes git@github.com
   ```
4. Force the suspected key:
   ```bash
   ssh -T -o BatchMode=yes -o IdentitiesOnly=yes \
     -i ~/.ssh/<custom-key> git@github.com
   ```

If the forced-key test says `You've successfully authenticated, but GitHub does not provide shell access`, the key is valid and registered; routing is the problem. GitHub's successful SSH test commonly exits with status 1 because it provides no shell, so interpret the message as well as the exit code.

Use `ssh-keygen -lf ~/.ssh/<custom-key>.pub` to report the fingerprint without exposing private-key material. Never read or print the private key.

## Durable fixes

### Host-wide SSH configuration

Add a `github.com` host block:

```sshconfig
Host github.com
    HostName github.com
    User git
    IdentityFile ~/.ssh/<custom-key>
    IdentitiesOnly yes
```

Keep `~/.ssh` mode `700`, private keys mode `600`, public keys mode `644`, and `~/.ssh/config` mode `600`.

### Repository-local routing

When only one repository should use the key, avoid changing global SSH behavior:

```bash
git config core.sshCommand \
  'ssh -i /absolute/path/to/private-key -o IdentitiesOnly=yes'
```

This is especially useful when file-policy tooling protects `~/.ssh/config`, or when multiple GitHub identities need repository-specific keys.

### SSH agent

For a session-scoped fix:

```bash
ssh-add ~/.ssh/<custom-key>
```

This may not survive logout or restart unless an agent/keychain service restores it.

## Verification sequence

1. Verify authentication with the selected routing.
2. Use `git ls-remote origin` as a read-only repository access check.
3. Confirm the target repository and branch before writing.
4. Push explicitly and establish tracking:
   ```bash
   git push -u origin main
   ```
5. Verify local and remote refs:
   ```bash
   git status --short --branch
   git rev-parse HEAD
   git rev-parse origin/main
   git ls-remote --heads origin main
   ```

Do not treat adding an upstream as the authentication fix: `git push -u` establishes branch tracking only after SSH authentication succeeds.