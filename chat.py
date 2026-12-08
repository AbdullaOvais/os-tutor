from store import Store
from tutor import Tutor, label

tutor = Tutor(Store())
history = []
print("OS Tutor ready. Ask a question (empty line to quit).")

while True:
    question = input("\nYou: ").strip()
    if not question:
        break
    answer, hits, solver_output = tutor.ask(question, history)
    print(f"\nTutor: {answer}\n")
    for i, h in enumerate(hits, 1):
        print(f"  [{i}] {label(h)}")
    history += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
