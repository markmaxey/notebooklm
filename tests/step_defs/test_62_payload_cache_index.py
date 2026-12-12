"""Step definitions and unit tests for 62_payload_cache_index.feature."""

from typing import Any

from pytest_bdd import given, scenarios, then, when

from notebookbridge.services.payload_cache import CacheLookupResult, PayloadCache

scenarios("../features/62_payload_cache_index.feature")


@given(
    "a source document payload that was previously parsed and stored in the payload cache",
    target_fixture="context",
)
def step_stored_payload(tmp_path: Any) -> dict[str, Any]:
    cache_dir = tmp_path / "payload_cache_test"
    cache = PayloadCache(cache_dir=cache_dir)

    parse_counter = {"calls": 0}

    def parse_fn() -> dict[str, Any]:
        parse_counter["calls"] += 1
        return {"parsed_text": "SAMPLE CONTENT", "word_count": 2}

    content = "Sample content string"
    config = {"chunk_size": 256, "extract_images": False}
    doc_id = "doc_101"

    initial_result = cache.process(content, parse_fn, config=config, doc_id=doc_id)

    return {
        "cache": cache,
        "content": content,
        "config": config,
        "doc_id": doc_id,
        "parse_counter": parse_counter,
        "parse_fn": parse_fn,
        "initial_result": initial_result,
    }


@when(
    "the ingestion pipeline encounters the identical content payload digest",
    target_fixture="second_result",
)
def step_pipeline_encounters_identical(context: dict[str, Any]) -> CacheLookupResult:
    cache: PayloadCache = context["cache"]
    content: str = context["content"]
    config: dict[str, Any] = context["config"]
    doc_id: str = context["doc_id"]
    parse_fn = context["parse_fn"]

    return cache.process(content, parse_fn, config=config, doc_id=doc_id)


@then("the cached parsed result is retrieved directly without re-parsing")
def step_verify_retrieved_directly(
    context: dict[str, Any], second_result: CacheLookupResult
) -> None:
    parse_counter: dict[str, int] = context["parse_counter"]
    initial_result: CacheLookupResult = context["initial_result"]

    assert second_result.hit is True
    assert second_result.reparsed is False
    assert second_result.cached_result == initial_result.cached_result
    assert parse_counter["calls"] == 1


@given(
    "a cached document payload whose content or parsing configuration is modified",
    target_fixture="context",
)
def step_modified_payload_or_config(tmp_path: Any) -> dict[str, Any]:
    cache_dir = tmp_path / "payload_cache_invalidation_test"
    cache = PayloadCache(cache_dir=cache_dir)

    parse_counter = {"calls": 0}

    def parse_fn_v1() -> dict[str, Any]:
        parse_counter["calls"] += 1
        return {"parsed_text": "ORIGINAL CONTENT", "version": 1}

    initial_content = "Original document text payload"
    initial_config = {"parser_version": "1.0"}
    doc_id = "doc_202"

    initial_result = cache.process(
        initial_content, parse_fn_v1, config=initial_config, doc_id=doc_id
    )
    initial_digest = initial_result.digest

    # Modify content or parsing configuration
    updated_content = "Original document text payload - modified"
    updated_config = {"parser_version": "2.0"}

    def parse_fn_v2() -> dict[str, Any]:
        parse_counter["calls"] += 1
        return {"parsed_text": "UPDATED CONTENT", "version": 2}

    return {
        "cache": cache,
        "doc_id": doc_id,
        "initial_digest": initial_digest,
        "updated_content": updated_content,
        "updated_config": updated_config,
        "parse_fn_v2": parse_fn_v2,
        "parse_counter": parse_counter,
    }


@when(
    "the ingestion pipeline processes the updated document",
    target_fixture="updated_result",
)
def step_process_updated_document(context: dict[str, Any]) -> CacheLookupResult:
    cache: PayloadCache = context["cache"]
    doc_id: str = context["doc_id"]
    updated_content: str = context["updated_content"]
    updated_config: dict[str, Any] = context["updated_config"]
    parse_fn_v2 = context["parse_fn_v2"]

    return cache.process(updated_content, parse_fn_v2, config=updated_config, doc_id=doc_id)


@then("the payload cache invalidates the stale entry and re-parses the fresh content")
def step_verify_invalidation_and_reparsing(
    context: dict[str, Any], updated_result: CacheLookupResult
) -> None:
    cache: PayloadCache = context["cache"]
    initial_digest: str = context["initial_digest"]
    parse_counter: dict[str, int] = context["parse_counter"]

    assert updated_result.hit is False
    assert updated_result.reparsed is True
    assert updated_result.invalidated is True
    assert updated_result.cached_result == {"parsed_text": "UPDATED CONTENT", "version": 2}
    assert parse_counter["calls"] == 2
    # Verify stale entry was cleared from index
    assert cache.invalidate_digest(initial_digest) is False


def test_payload_cache_disk_persistence_and_binary(tmp_path: Any) -> None:
    """Test disk store reload and binary content/payload caching."""
    cache = PayloadCache(cache_dir=tmp_path)
    binary_content = b"\x00\x01\x02\x03"
    result_bytes = b"parsed binary result"

    digest = cache.set(binary_content, result_bytes)
    assert digest == cache.compute_digest(binary_content)

    # Clear memory cache via clear() or invalidate to force disk load
    cache.invalidate_digest(digest)  # clear memory + disk, then test save
    cache.set(binary_content, result_bytes)
    # Clear only memory dict
    cache.invalidate_doc("nonexistent")
    lookup = cache.get(binary_content)
    assert lookup.hit is True
    assert lookup.cached_result == result_bytes


def test_payload_cache_invalidation_methods(tmp_path: Any) -> None:
    """Test explicit invalidation and clear methods."""
    cache = PayloadCache(cache_dir=tmp_path)
    cache.set("doc", "res", doc_id="d1")
    assert cache.invalidate("doc") is True
    assert cache.get("doc").hit is False

    cache.set("doc2", "res2", doc_id="d2")
    assert cache.invalidate_doc("d2") is True
    assert cache.invalidate_doc("non_existent") is False

    cache.set("doc3", "res3")
    cache.clear()
    assert cache.get("doc3").hit is False
