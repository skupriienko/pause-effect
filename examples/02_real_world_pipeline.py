"""Real-world document comparison and hook-ceiling compression pipeline."""

from __future__ import annotations

from pause_effect import compare_documents, compress_context


def main() -> None:
    doc_a = "Architecture: PostgreSQL outbox guarantees idempotent delivery. Latency fell from 420 ms to 19 ms."
    doc_b = "Architecture: Kafka consumer groups guarantee idempotent delivery. Latency fell from 300 ms to 25 ms."
    diff = compare_documents(doc_a, doc_b)
    print("Jaccard:", diff.jaccard_similarity, "Shared:", diff.shared_terms)

    long_doc = (doc_a + " ") * 120
    skeleton = compress_context(long_doc, max_chars=4000)
    print("Original chars:", len(long_doc), "-> Compressed chars:", len(skeleton.compressed_text))


if __name__ == "__main__":
    main()
