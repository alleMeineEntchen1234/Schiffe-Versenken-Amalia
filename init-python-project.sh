#!/usr/bin/env nix-shell
#! nix-shell -i bash -p bash gum

# -------------------------
# Config
# -------------------------
TEMPLATE_OWNER="Profianton"
TEMPLATE_REPO="template"
# -------------------------
# 1. Fetch remote branches dynamically
# -------------------------
echo "Fetching templates..."

branches=$(
  gh api "repos/$TEMPLATE_OWNER/$TEMPLATE_REPO/branches" \
    --jq '.[].name'
)
if [ -z "$branches" ]; then
  echo "Failed to fetch branches from template repo."
  exit 1
fi

# -------------------------
# 2. Select template
# -------------------------

template=$(gum choose --header="Select template branch:"<<< "$branches")

if [ -z "$template" ]; then
  echo "No template selected. Aborting."
  exit 1
fi
echo "Using template: $template"

# -------------------------
# 4. Get default branch name from git config
# -------------------------
default_branch=$(git config --global init.defaultBranch)
default_branch=${default_branch:-main}

echo "Using branch name: $default_branch"

# -------------------------
# 5. Clone selected branch
# -------------------------
echo "Cloning branch '$template'..."
gh repo clone "$TEMPLATE_OWNER/$TEMPLATE_REPO" . -- --branch "$template" --single-branch


# -------------------------
# 6. update git config
# -------------------------
git remote rename origin upstream
git checkout -b "upstream"
git checkout -b "$default_branch"
git branch --set-upstream-to="upstream/$template" "upstream"
git branch -d "$template"


# -------------------------
# 7. GitHub push option
# -------------------------

if nix-shell -p gum --run 'gum confirm "Create GitHub repo and push?"'; then
  visibility=$(nix-shell -p gum --run 'gum choose public private')

  gh repo create \
    --remote=origin \
    --source=. \
    --push \
    --$(echo "$visibility")

  echo "GitHub repo created and pushed."
else
  echo "Skipping GitHub push."
fi
if [[ -f setup.sh ]]; then
  ./setup.sh
fi
echo "Done."
