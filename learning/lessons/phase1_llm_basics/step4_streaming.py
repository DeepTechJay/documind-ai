"""
STEP 4 — Streaming: show the answer word by word, like ChatGPT does.

Run:   python -m learning.lessons.phase1_llm_basics.step4_streaming

You will learn:
    - .invoke()  -> wait, then get the WHOLE answer at once
    - .stream()  -> get the answer in small pieces as it's being written
"""

import time

from app.llm import get_llm

llm = get_llm("gemini")  # Gemini writes a bit slower, so streaming is easier to see
prompt = "Write 5 short tips for keeping business documents organised."

# ---------------------------------------------------------------
# Part A: invoke — you stare at an empty screen, then everything appears
# ---------------------------------------------------------------
print("=== Part A: invoke (wait for everything) ===")
start = time.time()
answer = llm.invoke(prompt)
print(answer.text)
print(f"⏱️  You waited {time.time() - start:.1f}s before seeing ANY text.\n")

# ---------------------------------------------------------------
# Part B: stream — text appears piece by piece
# ---------------------------------------------------------------
print("=== Part B: stream (pieces arrive one by one) ===")
start = time.time()
first_piece_time = None

for chunk in llm.stream(prompt):          # each 'chunk' is a small piece of the answer
    if chunk.text and first_piece_time is None:
        first_piece_time = time.time() - start
    print(chunk.text, end="", flush=True)  # print without a new line, show it right away

if first_piece_time is not None:
    print(f"\n⏱️  First words appeared after only {first_piece_time:.1f}s.")

# 👉 Total time is about the same. But with streaming the user sees
#    words almost immediately, so the app FEELS much faster.
