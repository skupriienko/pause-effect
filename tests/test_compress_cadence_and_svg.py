"""Red/Green tests for pause-effect context compression, cadence profiling, similarity, and SVG."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from pause_effect import (
    compare_documents,
    compress_context,
    profile_cadence,
    render_pause_svg,
    sample_text,
)


def test_compress_context_respects_budget_and_preserves_headings_and_themes() -> None:
    doc = (
        "# System Architecture\n"
        "Invariant: all outputs must stay under 8000 characters.\n"
        + " ".join(
            [f"Background filler sentence number {i} adds redundant verbosity without new entities." for i in range(40)]
        )
        + "\nCritical Finding: pause anchors preserve key semantics."
    )
    skel = compress_context(doc, target_ratio=0.25, max_chars=900)
    assert len(skel.compressed_text) <= 900
    assert skel.compression_ratio < 0.5
    assert "# System Architecture" in skel.compressed_text
    assert "Invariant:" in skel.compressed_text
    assert skel.kept_segments >= 2
    assert skel.original_chars == len(doc)


def test_profile_cadence_distinguishes_monotone_vs_varied_prose() -> None:
    monotone = "One two three four. Five six seven eight. Nine ten eleven twelve. " * 6
    varied = sample_text("en")
    p_mono = profile_cadence(monotone)
    p_varied = profile_cadence(varied)
    assert p_mono.pause_count >= 12
    assert p_varied.pause_count >= 12
    assert p_varied.clause_len_stddev > p_mono.clause_len_stddev
    assert p_varied.burstiness > p_mono.burstiness
    assert p_varied.tier_entropy_bits > p_mono.tier_entropy_bits


def test_compare_documents_topical_similarity() -> None:
    a = sample_text("en")
    b = (
        "Python offers high-level data structures, dynamic typing, and an extensive standard library. "
        "C extensions customize the Python interpreter."
    )
    c = (
        "Sourdough fermentation relies on wild yeast, lactobacilli, hydration, and oven spring; "
        "crust caramelization develops during baking."
    )
    sim_ab = compare_documents(a, b)
    sim_ac = compare_documents(a, c)
    assert 0.0 <= sim_ac.cosine_similarity < sim_ab.cosine_similarity <= 1.0
    assert len(sim_ab.shared_terms) >= 1


def test_render_pause_svg_produces_valid_zero_dep_svg() -> None:
    svg = render_pause_svg(sample_text("en"), top_k=10, title="Python Tutorial Pause Profile")
    assert svg.startswith("<svg ")
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg")
    assert "Python Tutorial Pause Profile" in svg
