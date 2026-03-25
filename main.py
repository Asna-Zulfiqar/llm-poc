"""
Self-Rewrite Proof of Concept
==============================
Demonstrates an LLM reading its own code, proposing a change,
and applying it via git commit — the core skill for the Upwork job.

Setup:
    pip install openai python-dotenv
    Create a .env file with: OPENROUTER_API_KEY=your_key_here
    Get a free key at: https://openrouter.ai/keys
    Run: python self_rewrite_poc.py

The script will:
1. Read its own source code
2. Ask the LLM to propose ONE small improvement (as a before/after block)
3. Show you the proposed change
4. Ask for your approval
5. On approval: apply the change, git add, git commit
"""

import os
import sys
import subprocess
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# ── Config ────────────────────────────────────────────────────────────────────
API_KEY   = os.getenv("OPENROUTER_API_KEY")
BASE_URL  = "https://openrouter.ai/api/v1"
MODEL = "meta-llama/llama-3.1-8b-instruct"
THIS_FILE = Path(__file__).resolve()

# ── LLM client ────────────────────────────────────────────────────────────────
client = OpenAI(api_key=API_KEY, base_url=BASE_URL)


def read_own_code() -> str:
    """Step 1: Read this script's own source code."""
    return THIS_FILE.read_text(encoding="utf-8")


def propose_change(source_code: str) -> dict:
    """
    Step 2: Send source to LLM and ask for ONE improvement.
    Returns dict with keys: explanation, old_code, new_code
    """
    prompt = f"""You are a code improvement assistant. 
I will show you a Python script. Propose ONE small, safe improvement.

Rules:
- Change only 1–3 lines
- The change must be syntactically valid Python
- Do NOT change the overall logic or imports dramatically
- Return your response in EXACTLY this format (no extra text):

EXPLANATION: <one sentence describing the change>
OLD:
<the exact lines to replace, copied verbatim>
NEW:
<the replacement lines>

Here is the script:
---
{source_code}
---
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=800,
        temperature=0.3,
    )

    raw = response.choices[0].message.content.strip()
    return parse_proposal(raw)


def parse_proposal(raw: str) -> dict:
    """Parse the LLM's structured response into a dict."""
    try:
        lines = raw.splitlines()
        explanation = ""
        old_lines = []
        new_lines = []
        section = None

        for line in lines:
            if line.startswith("EXPLANATION:"):
                explanation = line.replace("EXPLANATION:", "").strip()
            elif line.strip() == "OLD:":
                section = "old"
            elif line.strip() == "NEW:":
                section = "new"
            elif section == "old":
                old_lines.append(line)
            elif section == "new":
                new_lines.append(line)

        return {
            "explanation": explanation,
            "old_code": "\n".join(old_lines),
            "new_code": "\n".join(new_lines),
            "raw": raw,
        }
    except Exception as e:
        print(f"[parse error] Failed to parse LLM response: {e}. Please check the raw response:\n{raw}")
        return None


def show_diff(proposal: dict):
    """Step 3: Show the proposed change to the human moderator."""
    print("\n" + "="*60)
    print("PROPOSED CHANGE")
    print("="*60)
    print(f"\nExplanation: {proposal['explanation']}\n")
    print("--- REMOVE ---")
    print(proposal["old_code"])
    print("+++ ADD +++")
    print(proposal["new_code"])
    print("="*60)


def apply_change(source_code: str, proposal: dict) -> bool:
    """Step 4: Apply the change by replacing old_code with new_code."""
    old = proposal["old_code"]
    new = proposal["new_code"]

    if old not in source_code:
        print("\n[error] Could not find the OLD block in the file.")
        print("The LLM may have slightly misquoted the original. Aborting.")
        return False

    new_source = source_code.replace(old, new, 1)
    THIS_FILE.write_text(new_source, encoding="utf-8")
    print("\n[✓] Change applied to file.")
    return True


def git_commit(message: str):
    """Step 5: Stage and commit the changed file."""
    try:
        subprocess.run(["git", "add", str(THIS_FILE)], check=True)
        subprocess.run(["git", "commit", "-m", message], check=True)
        print(f"[✓] Git commit done: '{message}'")
    except subprocess.CalledProcessError as e:
        print(f"[git error] {e}")
        print("Tip: make sure this script is inside a git repo.")
        print("Run: git init && git add . && git commit -m 'initial'")


def git_init_if_needed():
    """Create a git repo and initial commit if one doesn't exist."""
    if not (THIS_FILE.parent / ".git").exists():
        print("[info] No git repo found. Initialising...")
        subprocess.run(["git", "init"], cwd=THIS_FILE.parent, check=True)
        subprocess.run(["git", "add", str(THIS_FILE)], check=True)
        subprocess.run(
            ["git", "commit", "-m", "initial commit: self_rewrite_poc"],
            cwd=THIS_FILE.parent,
            check=True,
        )
        print("[✓] Git repo initialised with initial commit.")


# ── Main flow ─────────────────────────────────────────────────────────────────
def main():
    if not API_KEY:
        print("[error] OPENROUTER_API_KEY not found. Create a .env file with your key.")
        print("        Get a free key at: https://openrouter.ai/keys")
        sys.exit(1)

    print("Self-Rewrite PoC")
    print("----------------")
    print(f"Target file: {THIS_FILE.name}\n")

    # Ensure we have a git repo to commit into
    git_init_if_needed()

    # Step 1: Read own code
    print("[1] Reading own source code...")
    source = read_own_code()
    print(f"    {len(source.splitlines())} lines read.")

    # Step 2: Ask LLM for a change
    print("[2] Asking LLM for an improvement...")
    proposal = propose_change(source)

    if not proposal or not proposal.get("old_code"):
        print("[error] LLM did not return a usable proposal. Try again.")
        sys.exit(1)

    # Step 3: Show to human moderator
    show_diff(proposal)

    # Human approval gate
    answer = input("\nApply this change? [y/N]: ").strip().lower()
    if answer != "y":
        print("Change rejected. No files modified.")
        sys.exit(0)

    # Step 4: Apply the change
    success = apply_change(source, proposal)
    if not success:
        sys.exit(1)

    # Step 5: Git commit
    commit_msg = f"ai-improvement: {proposal['explanation'][:72]}"
    git_commit(commit_msg)

    print("\n[Done] The script has safely edited and committed itself.")
    print("Run 'git log --oneline' to see the history.")


if __name__ == "__main__":
    main()