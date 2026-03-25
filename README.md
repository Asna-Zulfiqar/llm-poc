# Self-Rewrite Proof of Concept

Demonstrates an LLM reading its own code, proposing a change, and applying it via git commit.

## Setup:

- `pip install openai python-dotenv`
- Create a `.env` file with:
  ```
  OPENROUTER_API_KEY=your_key_here
  ```
- Get a free key at: [https://openrouter.ai/keys](https://openrouter.ai/keys)
- Run:
  ```
  python main.py
  ```

## The script will:
1. Read its own source code
2. Ask the LLM to propose **ONE** small improvement (as a before/after block)
3. Show you the proposed change
4. Ask for your approval
5. On approval: apply the change, `git add`, `git commit`