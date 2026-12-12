Feature: 21.2 Content-Addressed Payload Cache & Fast In-Memory Digest Index

  Scenario: Bypassing re-parsing for cached document matching content payload hash
    Given a source document payload that was previously parsed and stored in the payload cache
    When the ingestion pipeline encounters the identical content payload digest
    Then the cached parsed result is retrieved directly without re-parsing

  Scenario: Cache invalidation on configuration or payload modification
    Given a cached document payload whose content or parsing configuration is modified
    When the ingestion pipeline processes the updated document
    Then the payload cache invalidates the stale entry and re-parses the fresh content
