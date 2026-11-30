# Automatic GitHub → PyPI releases

This guide connects the `devsllm` GitHub repository to PyPI with **Trusted Publishing**. After the one-time setup, pushing a version tag starts the release workflow.

```text
Update code and version → commit → push a version tag
    → GitHub Actions builds the package → PyPI receives the release
```

**The workflow is not connected until you commit and push these files and configure PyPI yourself.** A normal commit or a change to `CHANGELOG.md` alone does not publish anything.

## Files included

| File | Purpose |
| :--- | :--- |
| `.github/workflows/publish.yml` | Starts on `v*` tags, builds the wheel and source archive, and publishes with Trusted Publishing. |
| `scripts/verify_release.py` | Checks that the tag matches `pyproject.toml` and `devsllm/version.py` before building. It runs in GitHub Actions with Python 3.12. |
| `scripts/prepare_release.py` | Optionally updates both version files and adds a changelog entry on your computer. |
| `PYPI_README.md` | The description included in the PyPI package metadata. |

The prepare script makes local file changes only. It does **not** commit, tag, push, contact GitHub or PyPI, or run tests. The workflow builds and publishes; it does **not** run the test suite. Review your release and run any checks you choose before creating a tag.

## Step 1: Put the files in your GitHub repository

Choose or create a GitHub repository you can push to. Clone that repository to your computer, then copy the **full updated source archive** into the checkout, preserving the checkout's `.git` directory and including hidden files such as `.github/workflows/publish.yml`. The wheel-and-sdist-only PyPI bundle is not a source checkout and cannot run this workflow. If your checkout still has the old `src/` package, remove it only after confirming the replacement root `devsllm/` directory is in place. Review changes carefully so you do not overwrite unrelated work.

If your local project is not already connected to GitHub, create a repository, then initialize Git and add its actual URL (replace the placeholders):

```bash
git init
git remote add origin https://github.com/YOUR_GITHUB_OWNER/YOUR_REPOSITORY.git
```

If `origin` already exists, check `git remote -v` rather than adding it again. Use your chosen branch name in the push commands below; GitHub authentication must be configured on your computer.

Review the changes and commit them. For example, on a branch named `main`:

```bash
git status
git add -A
git diff --cached
git commit -m "Add automated PyPI publishing"
git push origin main
```

**Review the staged files carefully before committing.** Do not commit credentials, private data or unrelated work. Replace `main` with your actual branch name if different. Pushing these files to a branch does not itself trigger publication.

## Step 2: Configure Trusted Publishing on PyPI

Sign in to [PyPI](https://pypi.org/) with the account that will own the project.

**If `devsllm` is not published yet:** open your account's **Publishing** section and add a *pending publisher* for GitHub Actions. A pending publisher can create the project on its first successful upload, but it does not reserve the name beforehand. [PyPI's new-project guide](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).

**If you already published `devsllm`:** open **Your projects → devsllm → Manage → Publishing** and add a trusted GitHub publisher. [PyPI's existing-project guide](https://docs.pypi.org/trusted-publishers/adding-a-publisher/).

Enter the following values, matching the repository and workflow exactly:

| Field | Value |
| :--- | :--- |
| PyPI project name (pending publisher) | `devsllm` |
| GitHub owner | Your repository owner, for example `Adarshukumar` |
| GitHub repository | Your repository name, for example `devsllm` |
| Workflow filename | `publish.yml` |
| GitHub environment | `pypi` |

If you use a different owner or repository, enter the actual values for that repository instead. If the environment field does not match the workflow, authentication will fail. You need permission to configure the project on PyPI and to push to the GitHub repository.

In GitHub, configure the `pypi` environment under the repository's **Settings → Environments**. Use appropriate branch/tag restrictions and, where available, required reviewers for release approval. If approval is enabled, publication waits for approval rather than completing immediately.

Trusted Publishing uses GitHub's short-lived identity token. **Do not put a PyPI API token in the workflow, source code, chat or Git history.**

## Step 3: Publish the first version

The current project version is `1.0.0`. If that version is **not yet on PyPI**, and the updated workflow is committed and pushed, create and push a matching tag from the commit you intend to release:

```bash
git tag v1.0.0
git push origin v1.0.0
```

Then open the repository on GitHub, select **Actions → Publish to PyPI**, and inspect the run. Approve the `pypi` environment if your repository requires approval. A successful run should publish the wheel and source distribution to PyPI; verify the result on the project page.

If `1.0.0` already exists on PyPI, do **not** republish it. Prepare a new version instead. A pending publisher also does not guarantee that the name will still be available when you publish.

## Step 4: Publish future versions

For example, to prepare `1.0.1`:

1. Make your code changes.
2. From the project root, run:

   ```bash
   python scripts/prepare_release.py 1.0.1 --notes "Describe what changed"
   ```

3. Review the edits. The script updates `pyproject.toml`, `devsllm/version.py`, and `CHANGELOG.md`. It supports stable `X.Y.Z` versions and requires a version greater than the current one; for other version formats, update the files manually.
4. Update `PYPI_README.md` too if you want to change the PyPI description. Changelog edits are not automatically copied into that description.
5. Review, commit, and push your changes. Then create and push the matching tag:

   ```bash
   git status
   git add -A
   git diff --cached
   git commit -m "Release 1.0.1"
   git push origin main
   git tag v1.0.1
   git push origin v1.0.1
   ```

   Replace `main` if your branch has a different name. Never stage secrets or unrelated changes.
6. Check the GitHub Actions run and PyPI project page. Once the release is available, users can upgrade with:

   ```bash
   python -m pip install --upgrade devsllm
   ```

PyPI release versions cannot be reused. A tag must exactly match both version declarations—for example, `v1.0.1` matches `1.0.1`—or the workflow stops before building. Users' installed packages do not update automatically.

## Troubleshooting

| Problem | What to check |
| :--- | :--- |
| Workflow does not start | The updated workflow is committed and the `vX.Y.Z` tag was pushed to the correct GitHub repository. |
| Version mismatch | The tag, `pyproject.toml`, and `devsllm/version.py` agree. |
| Trusted publisher error | PyPI owner, repository, workflow filename and environment match exactly; the workflow uses the `pypi` environment. |
| Waiting for approval | Check the `pypi` environment's required reviewers in GitHub. |
| Version already exists | Prepare a new version. Do not overwrite an existing PyPI release. |
| Partial upload | Inspect PyPI before retrying; a version may already contain one of the files. |

Official references: [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/) and the [Python Packaging guide](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/).
