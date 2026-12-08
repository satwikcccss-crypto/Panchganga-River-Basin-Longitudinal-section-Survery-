# Upload and commit in a Codespace

1. Open the repository, then **Code → Codespaces → Create codespace on main**.
2. Drag `Panchganga-River-Basin_repo_files.zip` into the file explorer (left panel).
3. In the terminal:

```bash
unzip -o -q Panchganga-River-Basin_repo_files.zip -d /tmp
cp -r /tmp/Panchganga-River-Basin/. .
rm -f Panchganga-River-Basin_repo_files.zip HOW_TO_COMMIT.md
git config user.name "Satwik K Udupi"
git config user.email "satwikcccss-crypto@users.noreply.github.com"
git add -A
git commit -m "Add Panchganga River Basin atlas: data, scripts, maps, reports and documentation"
git push
```

4. Release: on GitHub, open **Releases → Draft a new release**. Use tag `v1.0.0` and title "Panchganga River Basin Atlas v1.0.0". Paste the text of `RELEASE_NOTES.md`, attach the six release files and click **Publish release**.
