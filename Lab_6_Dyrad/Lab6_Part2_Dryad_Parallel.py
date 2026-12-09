"""
LAB 6 (Part 2): Parallel Branch -- "word_lengths" runs beside group/count/sort

This script extends the word-count DAG by adding a parallel branch:
    read -> split -> group -> count -> sort
                  └─> word_lengths  (runs in parallel with group/count/sort)
"""

import threading
import time

TEXT = """distributed systems are fun
map reduce is a programming model
dryad generalizes map reduce into a dag
fun fun fun distributed computing"""


def vertex_read(_inputs):
    print("[VERTEX read]  loading input as a table of lines")
    return TEXT.strip().split("\n")


def vertex_split(inputs):
    lines = inputs["read"]
    print("[VERTEX split] splitting every line into words")
    words = []
    for line in lines:
        words.extend(line.split())
    return words


def vertex_group(inputs):
    words = inputs["split"]
    print("[VERTEX group] grouping words into buckets by value")
    time.sleep(0.2)  # simulate work so parallel overlap is visible
    groups = {}
    for word in words:
        groups.setdefault(word, []).append(word)
    return groups


def vertex_count(inputs):
    groups = inputs["group"]
    print("[VERTEX count] counting how many words fall in each bucket")
    return {word: len(bucket) for word, bucket in groups.items()}


def vertex_sort(inputs):
    counts = inputs["count"]
    print("[VERTEX sort]  sorting counts highest to lowest")
    return sorted(counts.items(), key=lambda kv: -kv[1])


def vertex_word_lengths(inputs):
    words = inputs["split"]
    print("[VERTEX word_lengths] computing average word length (parallel branch)")
    time.sleep(0.2)  # simulate work so parallel overlap is visible
    return sum(len(w) for w in words) / len(words)


# Define the DAG: "group" and "word_lengths" both depend on "split",
# so they run in parallel once "split" finishes.
DAG = {
    "read":         {"deps": [],        "fn": vertex_read},
    "split":        {"deps": ["read"],  "fn": vertex_split},
    "group":        {"deps": ["split"], "fn": vertex_group},
    "count":        {"deps": ["group"], "fn": vertex_count},
    "sort":         {"deps": ["count"], "fn": vertex_sort},
    "word_lengths": {"deps": ["split"], "fn": vertex_word_lengths},
}


def run_dag(dag):
    """Run every vertex in its own thread after its dependencies finish."""
    results = {}
    lock = threading.Lock()
    threads = {}

    def worker(name, node):
        # Wait for all upstream dependencies to finish
        for dep in node["deps"]:
            threads[dep].join()

        with lock:
            inputs = {dep: results[dep] for dep in node["deps"]}

        start = time.time()
        output = node["fn"](inputs)

        with lock:
            results[name] = output

        print(f"[JOB MANAGER] vertex '{name}' finished in {time.time() - start:.3f}s")

    for name, node in dag.items():
        threads[name] = threading.Thread(target=worker, args=(name, node))

    print("[JOB MANAGER] starting all vertices (each waits for its own dependencies)")
    for t in threads.values():
        t.start()
    for t in threads.values():
        t.join()

    return results


def main():
    results = run_dag(DAG)
    print("\n[JOB MANAGER] FINAL OUTPUT (top word counts):")
    for word, count in results["sort"][:5]:
        print(f"  {word:12s} {count}")
    print(f"\n[JOB MANAGER] average word length: {results['word_lengths']:.2f}")


if __name__ == "__main__":
    main()
